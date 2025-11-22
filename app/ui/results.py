"""Helper utilities to prepare data for results dashboards."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from app.domain.models import Escenario, Laboratorio
from app.engine.assign import AssignmentResult
from app.engine.sim import SimulationResult, StepTrace


@dataclass
class ChartSeries:
    name: str
    data: List[Dict[str, Any]]


@dataclass
class ResultsPanelData:
    gantt_por_celda: ChartSeries
    gantt_por_muestra: ChartSeries
    utilizacion: Dict[str, float]
    esperas: Dict[str, float]
    cuellos: List[Any]
    tandas: Dict[str, int]
    warnings: List[str] = field(default_factory=list)


def build_results_panel(
    assignment: AssignmentResult,
    simulation: SimulationResult,
) -> ResultsPanelData:
    gantt_cell = _gantt_by_cell(simulation.gantt)
    gantt_sample = _gantt_by_sample(simulation.gantt)
    utilizacion = simulation.kpis.utilizacion_por_celda
    esperas = simulation.kpis.espera_media_por_tecnica
    cuellos = simulation.kpis.cuellos_top
    tandas = assignment.tandas_por_lab
    warnings = assignment.warnings
    return ResultsPanelData(
        gantt_por_celda=gantt_cell,
        gantt_por_muestra=gantt_sample,
        utilizacion=utilizacion,
        esperas=esperas,
        cuellos=cuellos,
        tandas=tandas,
        warnings=warnings,
    )


def _gantt_by_cell(traces: Sequence[StepTrace]) -> ChartSeries:
    data: Dict[str, List[Dict[str, Any]]] = {}
    for trace in traces:
        key = f"{trace.lab_id}::{trace.cell_id}"
        data.setdefault(key, []).append(
            {
                "step": trace.step_orden,
                "start": trace.start_h,
                "end": trace.end_h,
                "sample": trace.sample_id,
                "tecnica": trace.tecnica,
            }
        )
    return ChartSeries(
        name="Gantt por celda",
        data=[{"cell": key, "slots": sorted(slots, key=lambda slot: slot["start"])} for key, slots in data.items()],
    )


def _gantt_by_sample(traces: Sequence[StepTrace]) -> ChartSeries:
    data: Dict[str, List[Dict[str, Any]]] = {}
    for trace in traces:
        data.setdefault(trace.sample_id, []).append(
            {
                "step": trace.step_orden,
                "start": trace.start_h,
                "end": trace.end_h,
                "cell": f"{trace.lab_id}::{trace.cell_id}",
                "tecnica": trace.tecnica,
            }
        )
    return ChartSeries(
        name="Gantt por muestra",
        data=[
            {"sample": sample, "slots": sorted(slots, key=lambda slot: slot["start"])}
            for sample, slots in data.items()
        ],
    )


def clone_scenario_with_updates(
    escenario: Escenario,
    *,
    delta_capacidad: Optional[int] = None,
    delta_penalizacion_horas: Optional[float] = None,
) -> Escenario:
    """Return a shallow copy of the scenario with tweaked limits."""

    scenario_dict = escenario.to_dict()
    if delta_capacidad:
        scenario_dict["total_muestras"] = max(
            0, scenario_dict.get("total_muestras", 0) + delta_capacidad
        )
    if delta_penalizacion_horas:
        penalizaciones = scenario_dict.setdefault("reglas_asignacion", {}).setdefault(
            "penalizaciones_personalizadas_horas", {}
        )
        for lab_id in escenario.laboratorios_permitidos:
            penalizaciones[lab_id] = penalizaciones.get(lab_id, 0.0) + delta_penalizacion_horas
    return Escenario.from_dict(scenario_dict)


__all__ = [
    "ResultsPanelData",
    "ChartSeries",
    "build_results_panel",
    "clone_scenario_with_updates",
]
