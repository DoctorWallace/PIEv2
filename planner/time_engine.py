from dataclasses import dataclass
from math import ceil
from typing import Dict, Iterable, List, Optional, Tuple, Union

from django.db.models import QuerySet

from .models import Changeover, Resource, Technique, TimeRouteStep, Transport


@dataclass
class RunParams:
    n_samples: int = 1
    batch_size: Dict[str, int] = None
    unattended_frac: Dict[str, float] = None

    def __post_init__(self):
        if self.batch_size is None:
            self.batch_size = {}
        if self.unattended_frac is None:
            self.unattended_frac = {}


@dataclass
class TaskResult:
    tech_id: str
    technique_name: str
    stage: str
    category: str
    hotcell: bool
    n_batches: int
    calendar_hr: float
    hotcell_hr: float
    operator_hr: float
    cell_id: Optional[int]
    cell_name: Optional[str]
    concurrent_slots: int
    machines: int


@dataclass
class RouteTotals:
    route: List[str]
    n_samples: int
    per_task: List[TaskResult]
    total_calendar_hr: float
    total_hotcell_hr: float
    total_operator_hr: float
    cell_utilization: Dict[int, Dict[str, float]]


def _batched_cycles(n_items: int, batch_size: int) -> int:
    return ceil(n_items / max(1, batch_size))


def _calc_task_times(
    tech: Technique,
    n_items: int,
    batch_sz: int,
    unattended: float,
) -> Tuple[float, float, float, int]:
    cycles = _batched_cycles(n_items, batch_sz)
    unattended = min(max(unattended or 0.0, 0.0), 1.0)
    setup_total = cycles * tech.setup_hr
    processing_total = n_items * tech.duration_hr
    operator = setup_total + processing_total * (1.0 - unattended)
    unattended_hours = processing_total * unattended
    calendar = operator + unattended_hours
    hotcell = calendar if tech.hotcell else 0.0
    return calendar, operator, hotcell, cycles


def _resolve_step(
    step: Union[str, Technique, TimeRouteStep]
) -> Tuple[Technique, int, float, str, Optional[object]]:
    """
    Returns (technique, default_batch_size, default_unattended_frac, route_label)
    route_label keeps the identifier used to describe the route in outputs.
    """
    if isinstance(step, TimeRouteStep):
        tech = step.technique
        return (
            tech,
            step.default_batch_size or 1,
            step.default_unattended_fraction
            if step.default_unattended_fraction is not None
            else (tech.default_unattended_fraction or 0.0),
            tech.tech_id,
            step.cell,
        )
    if isinstance(step, Technique):
        return step, 1, step.default_unattended_fraction or 0.0, step.tech_id, None
    if isinstance(step, str):
        tech = Technique.objects.filter(tech_id=step).first()
        if not tech:
            raise ValueError(f"No Technique found with tech_id='{step}'")
        return tech, 1, tech.default_unattended_fraction or 0.0, tech.tech_id, None
    raise TypeError(f"Unsupported route step type: {type(step)}")


def compute_route_times(
    route: Iterable[Union[str, Technique, TimeRouteStep]],
    params: Optional[RunParams] = None,
) -> RouteTotals:
    """
    route: iterable of TimeRouteStep, Technique objects or technique ids (str).
    """
    if params is None:
        params = RunParams()

    results: List[TaskResult] = []
    route_labels: List[str] = []
    cell_stats: Dict[int, Dict[str, float]] = {}

    changeover_map = {
        (c.from_technique_id, c.to_technique_id): c.setup_time_hours
        for c in Changeover.objects.all()
    }
    transport_map = {
        (t.from_cell_id, t.to_cell_id): t for t in Transport.objects.all()
    }
    resource_map = {
        (r.cell_id, r.technique_id): r.machines
        for r in Resource.objects.filter(is_active=True)
    }

    prev_tech_id: Optional[int] = None
    prev_cell_id: Optional[int] = None

    for step in route:
        tech, default_batch, default_unattended, route_label, cell = _resolve_step(step)
        batch_key = tech.tech_id
        batch_size = params.batch_size.get(batch_key, default_batch)
        unattended = params.unattended_frac.get(batch_key, default_unattended)
        calendar_hr, operator_hr, hotcell_hr, cycles = _calc_task_times(
            tech, params.n_samples, batch_size, unattended
        )

        # Changeover penalties
        if prev_tech_id and prev_tech_id != tech.id:
            changeover = changeover_map.get((prev_tech_id, tech.id), 0.0)
            if changeover:
                calendar_hr += changeover
                operator_hr += changeover
                if tech.hotcell:
                    hotcell_hr += changeover

        # Transport penalties
        cell_id = cell.id if cell else None
        if prev_cell_id and cell_id and prev_cell_id != cell_id:
            transport = transport_map.get((prev_cell_id, cell_id))
            if transport:
                penalty = (
                    transport.travel_hours
                    + transport.equipment_hours
                    + transport.docs_hours
                    + transport.customs_hours
                )
                if penalty <= 0:
                    penalty = transport.time_hours
                calendar_hr += penalty
                operator_hr += transport.equipment_hours + transport.docs_hours

        machines = resource_map.get((cell_id, tech.id), 1 if cell_id else 1)
        concurrent_slots = cell.concurrent_slots if cell else 1

        result = TaskResult(
            tech_id=tech.tech_id,
            technique_name=tech.technique,
            stage=tech.stage,
            category=tech.category,
            hotcell=bool(tech.hotcell),
            n_batches=cycles,
            calendar_hr=calendar_hr,
            hotcell_hr=hotcell_hr,
            operator_hr=operator_hr,
            cell_id=cell_id,
            cell_name=cell.name if cell else None,
            concurrent_slots=concurrent_slots,
            machines=machines,
        )
        results.append(result)
        route_labels.append(route_label)

        if cell_id:
            stats = cell_stats.setdefault(
                cell_id,
                dict(
                    cell_name=cell.name,
                    calendar_hr=0.0,
                    operator_hr=0.0,
                    hotcell_hr=0.0,
                    concurrent_slots=concurrent_slots,
                    machines=machines,
                    phpd=cell.productive_hours_per_day,
                ),
            )
            stats['calendar_hr'] += calendar_hr
            stats['operator_hr'] += operator_hr
            stats['hotcell_hr'] += hotcell_hr
            stats['machines'] = machines
            stats['concurrent_slots'] = concurrent_slots
            stats['phpd'] = cell.productive_hours_per_day

        prev_tech_id = tech.id
        prev_cell_id = cell_id

    tot_cal = sum(r.calendar_hr for r in results)
    tot_hot = sum(r.hotcell_hr for r in results)
    tot_opr = sum(r.operator_hr for r in results)
    return RouteTotals(
        route=route_labels,
        n_samples=params.n_samples,
        per_task=results,
        total_calendar_hr=tot_cal,
        total_hotcell_hr=tot_hot,
        total_operator_hr=tot_opr,
        cell_utilization=cell_stats,
    )


def kpi_hotcell_fraction(totals: RouteTotals) -> float:
    """Fraction of time spent inside hot-cell over total calendar time."""
    return 0.0 if totals.total_calendar_hr == 0 else totals.total_hotcell_hr / totals.total_calendar_hr


def kpi_operator_fraction(totals: RouteTotals) -> float:
    """Fraction of operator attention hours over total calendar time."""
    return 0.0 if totals.total_calendar_hr == 0 else totals.total_operator_hr / totals.total_calendar_hr


def estimate_cells_needed(totals: RouteTotals, avail_hr_per_cell: float) -> float:
    """Rudimentary estimation of the number of cells required."""
    if avail_hr_per_cell <= 0:
        return float("inf")
    return totals.total_hotcell_hr / avail_hr_per_cell


def get_techniques_by_stage() -> Dict[str, List[Technique]]:
    """Groups techniques by their stage for UI helpers."""
    stages: Dict[str, List[Technique]] = {}
    techniques: QuerySet[Technique] = Technique.objects.all().order_by('stage', 'technique')
    for tech in techniques:
        stages.setdefault(tech.stage, []).append(tech)
    return stages


def get_technique_choices() -> List[Tuple[int, str]]:
    """Returns (pk, label) tuples for Django form widgets."""
    choices: List[Tuple[int, str]] = []
    for tech in Technique.objects.all().order_by('stage', 'technique'):
        label = f"{tech.technique} ({tech.stage})"
        choices.append((tech.pk, label))
    return choices


def get_default_batch_sizes() -> Dict[str, int]:
    """Sane defaults per technique_code for helper scripts/seed data."""
    return {
        "vibropolish": 6,
        "grind_polish": 3,
        "tensile_rt": 2,
        "charpy_rt": 5,
        "cut_disc": 2,
        "cut_wire": 1,
    }


def get_default_unattended_fractions() -> Dict[str, float]:
    """Default unattended fractions used by demo scripts."""
    return {
        "vibropolish": 0.85,
        "pips_bulk": 0.70,
        "tensile_ht": 0.60,
        "lcf_example": 0.50,
    }
