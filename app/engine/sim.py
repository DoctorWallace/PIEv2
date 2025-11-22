"""Discrete-event simulation engine built on SimPy."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import simpy

from app.catalog.durations import (
    DEFAULT_OPERATION_DURATIONS,
    DEFAULT_TECHNIQUE_DURATIONS,
    get_default_operation_duration,
    get_default_technique_duration,
)
from app.domain.models import (
    Escenario,
    HotCell,
    HotCellType,
    Laboratorio,
    TechniqueCapability,
    TechniqueType,
    Workflow,
    WorkflowStep,
)


@dataclass
class StepTrace:
    sample_id: str
    step_orden: int
    tecnica: Optional[str]
    lab_id: str
    cell_id: str
    start_h: float
    end_h: float
    wait_h: float
    service_h: float


@dataclass
class SimulationKPIs:
    makespan_h: float
    utilizacion_por_celda: Dict[str, float]
    espera_media_por_tecnica: Dict[str, float]
    wip_max: int
    cuellos_top: List[Tuple[str, float]]


@dataclass
class SimulationResult:
    kpis: SimulationKPIs
    gantt: List[StepTrace] = field(default_factory=list)


def simulate(
    escenario: Escenario,
    laboratorios: Sequence[Laboratorio],
    workflows: Sequence[Workflow],
    *,
    seed: Optional[int] = None,
    until: Optional[float] = None,
) -> SimulationResult:
    """Run a simplified discrete-event simulation returning KPIs + traces."""

    workflow = _resolve_workflow(escenario.workflow_id, workflows)
    labs = _filter_labs(escenario, laboratorios)
    env = simpy.Environment()
    rng = random.Random(seed)
    resources, cell_lookup = _build_resources(env, labs)
    gantt: List[StepTrace] = []
    cell_busy_time: Dict[str, float] = {key: 0.0 for key in resources.keys()}
    cell_wait_time: Dict[str, float] = {key: 0.0 for key in resources.keys()}
    tech_wait: Dict[str, float] = {}
    tech_service: Dict[str, float] = {}
    wip_active = 0
    wip_max = 0

    def process_sample(sample_idx: int):
        nonlocal wip_active, wip_max
        sample_id = f"sample-{sample_idx:03d}"
        previous_lab: Optional[Laboratorio] = None
        previous_cell: Optional[HotCell] = None
        for step in workflow.steps:
            lab, cell, capability = _select_cell(step, labs)
            if lab is None or cell is None:
                raise RuntimeError(f"Sin celda para el paso {step.orden}")
            transferencia_delay = _transfer_delay(previous_lab, lab, step, previous_cell)
            if transferencia_delay > 0:
                yield env.timeout(transferencia_delay)
            resource_key = _resource_key(lab.id, cell.id)
            resource = resources[resource_key]
            start_wait = env.now
            wip_active += 1
            wip_max = max(wip_max, wip_active)
            with resource.request() as req:
                yield req
                wait_time = env.now - start_wait
                durations = _resolve_durations(step, capability)
                duration = sum(durations)
                jitter = rng.uniform(0.95, 1.05)
                duration *= jitter
                service_start = env.now
                yield env.timeout(duration)
                service_end = env.now
                wip_active -= 1
                trace = StepTrace(
                    sample_id=sample_id,
                    step_orden=step.orden,
                    tecnica=step.tecnica.value if step.tecnica else step.operacion,
                    lab_id=lab.id,
                    cell_id=cell.id,
                    start_h=service_start,
                    end_h=service_end,
                    wait_h=wait_time,
                    service_h=duration,
                )
                gantt.append(trace)
                cell_busy_time[resource_key] += duration
                cell_wait_time[resource_key] += wait_time
                tecnica_key = trace.tecnica or "operacion"
                tech_wait[tecnica_key] = tech_wait.get(tecnica_key, 0.0) + wait_time
                tech_service[tecnica_key] = tech_service.get(tecnica_key, 0.0) + duration
            previous_lab = lab
            previous_cell = cell

    for idx in range(max(escenario.total_muestras, 0)):
        env.process(process_sample(idx))
    env.run(until=until)

    makespan = env.now
    utilizacion = _compute_utilization(cell_busy_time, makespan)
    espera_media = {
        tecnica: (tech_wait[tecnica] / max(tech_service[tecnica], 1e-6))
        for tecnica in tech_wait
    }
    cuellos = _top_bottlenecks(cell_wait_time, cell_busy_time)

    kpis = SimulationKPIs(
        makespan_h=makespan,
        utilizacion_por_celda=utilizacion,
        espera_media_por_tecnica=espera_media,
        wip_max=wip_max,
        cuellos_top=cuellos,
    )
    return SimulationResult(kpis=kpis, gantt=gantt)


def _resolve_workflow(workflow_id: str, workflows: Sequence[Workflow]) -> Workflow:
    for workflow in workflows:
        if workflow.id == workflow_id:
            return workflow
    raise ValueError(f"Workflow '{workflow_id}' no encontrado")


def _filter_labs(escenario: Escenario, labs: Sequence[Laboratorio]) -> List[Laboratorio]:
    if not escenario.laboratorios_permitidos:
        return list(labs)
    allowed = set(escenario.laboratorios_permitidos)
    return [lab for lab in labs if lab.id in allowed]


def _build_resources(env: simpy.Environment, labs: Sequence[Laboratorio]):
    resources: Dict[str, simpy.Resource] = {}
    lookup: Dict[str, HotCell] = {}
    for lab in labs:
        for cell in lab.hot_cells:
            key = _resource_key(lab.id, cell.id)
            resources[key] = simpy.Resource(env, capacity=max(cell.capacidad_concurrente, 1))
            lookup[key] = cell
    return resources, lookup


def _resource_key(lab_id: str, cell_id: str) -> str:
    return f"{lab_id}::{cell_id}"


def _select_cell(
    step: WorkflowStep, labs: Sequence[Laboratorio]
) -> Tuple[Laboratorio, HotCell, Optional[TechniqueCapability]]:
    for lab in labs:
        for cell in lab.hot_cells:
            if step.celda_requerida_tipo and cell.tipo_funcional != step.celda_requerida_tipo:
                continue
            capability = _pick_capability(cell, step)
            if capability is None and step.tecnica:
                continue
            if capability is None and step.celda_requerida_tipo is None:
                continue
            return lab, cell, capability
    raise RuntimeError(f"No hay celda compatible para step {step.orden}")


def _pick_capability(
    cell: HotCell, step: WorkflowStep
) -> Optional[TechniqueCapability]:
    if step.tecnica is None:
        return cell.tecnicas[0] if cell.tecnicas else None
    for capability in cell.tecnicas:
        if capability.technique == step.tecnica and capability.permitida:
            return capability
    return None


def _transfer_delay(
    previous_lab: Optional[Laboratorio],
    next_lab: Laboratorio,
    step,
    previous_cell: Optional[HotCell],
) -> float:
    delay = 0.0
    if previous_lab is None:
        return _lab_entry_delay(next_lab)
    if previous_lab.id != next_lab.id:
        delay += _lab_exit_delay(previous_lab)
        delay += _transport_delay(previous_lab, next_lab)
        delay += _lab_entry_delay(next_lab)
    elif previous_lab and previous_cell and step.celda_requerida_tipo:
        if not _cells_connected(previous_cell, next_lab, step.celda_requerida_tipo):
            delay += step.penalizacion_transferencia_horas or 0.0
            delay += _lab_entry_delay(next_lab) * 0.5
    else:
        delay += step.penalizacion_transferencia_horas or 0.0
    return delay


def _cells_connected(
    previous_cell: HotCell,
    lab: Laboratorio,
    dest_type: HotCellType,
) -> bool:
    targets = {cell.id for cell in lab.hot_cells if cell.tipo_funcional == dest_type}
    if not targets:
        return False
    if not previous_cell.conectada_por_esclusas:
        return False
    for adjacency in previous_cell.adyacencias:
        if adjacency.cell_id in targets:
            return True
    return False


def _lab_entry_delay(lab: Laboratorio) -> float:
    if not lab.logistica:
        return 0.0
    dias = (
        lab.logistica.dias_burocracia_entrada + lab.logistica.enfriamiento_obligatorio_dias
    )
    if lab.logistica.requiere_reempacado_especial:
        dias += 7.0
    return 24.0 * dias


def _lab_exit_delay(lab: Laboratorio) -> float:
    if not lab.logistica:
        return 0.0
    return 24.0 * lab.logistica.dias_burocracia_salida


def _transport_delay(prev_lab: Laboratorio, next_lab: Laboratorio) -> float:
    delays = []
    if prev_lab.logistica:
        delays.append(prev_lab.logistica.tiempo_transporte_horas)
    if next_lab.logistica and next_lab.logistica.tiempo_transporte_horas:
        delays.append(next_lab.logistica.tiempo_transporte_horas)
    return max(delays) if delays else 0.0


def _resolve_durations(step, capability) -> Tuple[float, float, float]:
    if capability:
        return (
            capability.setup_horas_operador,
            capability.run_horas_unattended,
            capability.teardown_horas_operador,
        )
    if step.tecnica:
        defaults = get_default_technique_duration(step.tecnica)
        return (
            defaults.get("setup_h", DEFAULT_TECHNIQUE_DURATIONS[TechniqueType.OTROS]["setup_h"]),
            defaults.get("run_h", DEFAULT_TECHNIQUE_DURATIONS[TechniqueType.OTROS]["run_h"]),
            defaults.get(
                "teardown_h",
                DEFAULT_TECHNIQUE_DURATIONS[TechniqueType.OTROS]["teardown_h"],
            ),
        )
    defaults = get_default_operation_duration(step.operacion or "")
    if defaults:
        return (
            defaults.get("setup_h", 0.5),
            defaults.get("run_h", 1.0),
            defaults.get("teardown_h", defaults.get("teardown_h", 0.25)),
        )
    # fallback neutro
    return (0.5, 2.0, 0.5)


def _compute_utilization(cell_busy_time: Dict[str, float], makespan: float) -> Dict[str, float]:
    if makespan <= 0:
        return {key: 0.0 for key in cell_busy_time}
    return {key: min(busy / makespan, 1.0) for key, busy in cell_busy_time.items()}


def _top_bottlenecks(
    wait_time: Dict[str, float], service_time: Dict[str, float], top: int = 3
) -> List[Tuple[str, float]]:
    ratios = []
    for key, wait in wait_time.items():
        service = service_time.get(key, 0.0)
        if service <= 0:
            continue
        ratios.append((key, wait / service))
    ratios.sort(key=lambda item: item[1], reverse=True)
    return ratios[:top]


__all__ = ["simulate", "SimulationResult", "SimulationKPIs", "StepTrace"]
