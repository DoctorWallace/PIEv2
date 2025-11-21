from __future__ import annotations

from datetime import timedelta
from typing import Dict, List, Optional

from .models import HotCell, Scenario, ScenarioStep, TransferPath

# Default transfer when no explicit path exists. Can be tuned later.
DEFAULT_TRANSFER_TIME = timedelta()


def _duration_seconds(value: Optional[timedelta]) -> float:
    """Return seconds from a timedelta (None treated as 0)."""
    if value is None:
        return 0.0
    return float(value.total_seconds())


def _humanize_seconds(seconds: float) -> str:
    """Convert seconds to a readable hh:mm:ss string."""
    total = int(round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def get_transfer_time(lab, origin: HotCell, destination: HotCell) -> timedelta:
    if origin == destination:
        return timedelta()
    path = TransferPath.objects.filter(
        laboratory=lab, origin_cell=origin, destination_cell=destination
    ).first()
    if path:
        return path.transfer_time
    return DEFAULT_TRANSFER_TIME


def simulate_scenario(scenario: Scenario, num_samples: Optional[int] = None) -> dict:
    """
    Very simple sequential simulation with capacity=1 per cell.

    - Samples arrive after scenario.arrival_delay.
    - Each step duration = setup_time + test_time (+ post_time if set).
    - Transfer time is added when changing cells; if missing, DEFAULT_TRANSFER_TIME is used.
    - Cells process one sample at a time; next sample waits until the cell is free.
    """

    steps: List[ScenarioStep] = list(
        scenario.steps.select_related("technique", "hot_cell").order_by("order")
    )
    if not steps:
        return {"error": "El escenario no tiene pasos definidos."}

    total_samples = num_samples or scenario.num_samples
    arrival_delay_seconds = _duration_seconds(scenario.arrival_delay)

    # Track when each cell becomes available again.
    cell_available: Dict[int, float] = {}
    sample_results: List[dict] = []
    step_totals: Dict[int, float] = {}

    for sample_idx in range(total_samples):
        current_time = arrival_delay_seconds
        previous_cell: Optional[HotCell] = None

        for step in steps:
            transfer_seconds = 0.0
            if previous_cell and previous_cell != step.hot_cell:
                transfer_seconds = _duration_seconds(
                    get_transfer_time(scenario.laboratory, previous_cell, step.hot_cell)
                )
                current_time += transfer_seconds

            cell_ready_at = cell_available.get(step.hot_cell_id, 0.0)
            start_time = max(current_time, cell_ready_at)

            duration_seconds = _duration_seconds(step.setup_time) + _duration_seconds(step.test_time)
            duration_seconds += _duration_seconds(step.post_time)

            end_time = start_time + duration_seconds

            cell_available[step.hot_cell_id] = end_time
            current_time = end_time
            previous_cell = step.hot_cell

            step_totals[step.order] = step_totals.get(step.order, 0.0) + duration_seconds

        sample_results.append({"sample": sample_idx + 1, "finish_seconds": current_time})

    total_time_seconds = max(res["finish_seconds"] for res in sample_results)

    stats = {
        "max_seconds": max(res["finish_seconds"] for res in sample_results),
        "min_seconds": min(res["finish_seconds"] for res in sample_results),
        "avg_seconds": sum(res["finish_seconds"] for res in sample_results) / total_samples,
    }

    return {
        "scenario": scenario,
        "num_samples": total_samples,
        "total_time_seconds": total_time_seconds,
        "total_time_human": _humanize_seconds(total_time_seconds),
        "sample_results": [
            {**res, "finish_human": _humanize_seconds(res["finish_seconds"])} for res in sample_results
        ],
        "step_totals": [
            {
                "order": step.order,
                "technique": step.technique.name,
                "hot_cell": step.hot_cell.name,
                "total_time_seconds": step_totals.get(step.order, 0.0),
                "total_time_human": _humanize_seconds(step_totals.get(step.order, 0.0)),
            }
            for step in steps
        ],
        "stats": {
            "max_seconds": stats["max_seconds"],
            "max_human": _humanize_seconds(stats["max_seconds"]),
            "min_seconds": stats["min_seconds"],
            "min_human": _humanize_seconds(stats["min_seconds"]),
            "avg_seconds": stats["avg_seconds"],
            "avg_human": _humanize_seconds(stats["avg_seconds"]),
        },
    }
