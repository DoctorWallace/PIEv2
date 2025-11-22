"""Heuristic assignment engine for labs and workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from app.domain.models import (
    Escenario,
    HotCell,
    HotCellType,
    Laboratorio,
    ReglasAsignacion,
    TechniqueCapability,
    TechniqueType,
    Workflow,
    WorkflowStep,
)


@dataclass
class LabAllocation:
    lab_id: str
    muestras: int
    tandas: int
    throughput: float
    tecnica_externa: bool
    utiliza_esclusa: bool
    penalizacion_transferencia_horas: float
    penalizacion_burocracia_horas: float
    cell_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "lab_id": self.lab_id,
            "muestras": self.muestras,
            "tandas": self.tandas,
            "throughput": self.throughput,
            "tecnica_externa": self.tecnica_externa,
            "utiliza_esclusa": self.utiliza_esclusa,
            "penalizacion_transferencia_horas": self.penalizacion_transferencia_horas,
            "penalizacion_burocracia_horas": self.penalizacion_burocracia_horas,
            "cell_ids": self.cell_ids,
        }


@dataclass
class StepAllocation:
    step: WorkflowStep
    labs: List[LabAllocation]
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "orden": self.step.orden,
            "tecnica": self.step.tecnica.value if self.step.tecnica else None,
            "operacion": self.step.operacion,
            "celda_requerida_tipo": self.step.celda_requerida_tipo.value
            if self.step.celda_requerida_tipo
            else None,
            "labs": [lab.to_dict() for lab in self.labs],
            "warnings": self.warnings,
        }


@dataclass
class AssignmentResult:
    steps: List[StepAllocation]
    tandas_por_lab: Dict[str, int]
    warnings: List[str]

    def to_dict(self) -> Dict[str, object]:
        return {
            "steps": [step.to_dict() for step in self.steps],
            "tandas_por_lab": dict(self.tandas_por_lab),
            "warnings": self.warnings,
        }


@dataclass
class _Candidate:
    lab: Laboratorio
    throughput: float
    cell_ids: List[str]
    tecnica_externa: bool
    utiliza_esclusa: bool
    transfer_penalty_h: float
    burocracia_penalty_h: float
    max_asignable: Optional[int]
    priority_weight: float = 1.0

    @property
    def score(self) -> float:
        penalty_factor = 1.0 + (self.transfer_penalty_h + self.burocracia_penalty_h) / 24.0
        if penalty_factor <= 0:
            penalty_factor = 1.0
        adjusted_throughput = self.throughput / penalty_factor
        if self.tecnica_externa:
            adjusted_throughput *= 0.35
        return adjusted_throughput * self.priority_weight


def assign_samples(
    escenario: Escenario,
    laboratorios: Sequence[Laboratorio],
    workflows: Sequence[Workflow],
    *,
    prefer_or_tools: bool = False,
    max_iterations: int = 2,
) -> AssignmentResult:
    """Greedy assignment honoring throughput, exclusas, and logistic limits."""

    workflow = _resolve_workflow(escenario.workflow_id, workflows)
    labs = _filter_labs(escenario, laboratorios)
    if prefer_or_tools:
        return assign_samples_with_ortools(escenario, labs, workflow)

    previous_cell_type: Optional[HotCellType] = None
    tandas_por_lab: Dict[str, int] = {}
    step_allocations: List[StepAllocation] = []
    overall_warnings: List[str] = []

    for step in workflow.steps:
        candidates = _build_candidates(
            step=step,
            labs=labs,
            escenario=escenario,
            previous_cell_type=previous_cell_type,
        )
        if not candidates:
            warning = f"No hay laboratorios con capacidad para el paso {step.orden}"
            step_allocations.append(StepAllocation(step=step, labs=[], warnings=[warning]))
            overall_warnings.append(warning)
            previous_cell_type = step.celda_requerida_tipo
            continue

        allocations, extra_warnings = _distribute(
            total_muestras=escenario.total_muestras,
            candidates=candidates,
            reglas=escenario.reglas_asignacion,
            max_iterations=max_iterations,
        )
        step_warnings = list(extra_warnings)
        step_labs: List[LabAllocation] = []
        for candidate, qty in allocations:
            if qty <= 0:
                continue
            tandas = _compute_tandas(candidate.lab, qty)
            tandas_por_lab[candidate.lab.id] = tandas_por_lab.get(candidate.lab.id, 0) + tandas
            step_labs.append(
                LabAllocation(
                    lab_id=candidate.lab.id,
                    muestras=qty,
                    tandas=tandas,
                    throughput=candidate.throughput,
                    tecnica_externa=candidate.tecnica_externa,
                    utiliza_esclusa=candidate.utiliza_esclusa,
                    penalizacion_transferencia_horas=candidate.transfer_penalty_h,
                    penalizacion_burocracia_horas=candidate.burocracia_penalty_h,
                    cell_ids=candidate.cell_ids,
                )
            )
            if candidate.tecnica_externa and escenario.reglas_asignacion.evitar_tecnicas_externas:
                step_warnings.append(
                    f"{candidate.lab.id}: Técnica externa usada en paso {step.orden}"
                )
        step_allocations.append(StepAllocation(step=step, labs=step_labs, warnings=step_warnings))
        overall_warnings.extend(step_warnings)
        previous_cell_type = step.celda_requerida_tipo

    return AssignmentResult(
        steps=step_allocations,
        tandas_por_lab=tandas_por_lab,
        warnings=overall_warnings,
    )


def assign_samples_with_ortools(
    escenario: Escenario,
    laboratorios: Sequence[Laboratorio],
    workflow: Workflow,
) -> AssignmentResult:
    """Hook for a future MILP formulation."""

    raise NotImplementedError(
        "Optimización exacta pendiente. Utiliza prefer_or_tools=False para la heurística."
    )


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


def _build_candidates(
    step: WorkflowStep,
    labs: Sequence[Laboratorio],
    escenario: Escenario,
    previous_cell_type: Optional[HotCellType],
) -> List[_Candidate]:
    reglas = escenario.reglas_asignacion
    candidates: List[_Candidate] = []
    for lab in labs:
        throughput, cell_ids, tecnica_externa = _calculate_lab_throughput(lab, step)
        if throughput <= 0 and not tecnica_externa:
            continue
        burocracia_penalty = _compute_burocracia_penalty(lab)
        transfer_penalty = step.penalizacion_transferencia_horas or 0.0
        exclusa_available = _has_esclusa_between(
            lab, previous_cell_type, step.celda_requerida_tipo
        )
        if previous_cell_type and not exclusa_available:
            transfer_penalty += _inner_transfer_penalty(lab)
        if escenario.reglas_asignacion.penalizaciones_personalizadas_horas.get(lab.id):
            transfer_penalty += escenario.reglas_asignacion.penalizaciones_personalizadas_horas[
                lab.id
            ]
        max_asignable = _max_samples_for_lab(lab, reglas)
        priority_weight = 1.0 + reglas.cuotas_por_lab.get(lab.id, 0.0)
        if step.celda_requerida_tipo:
            priority_weight += reglas.cuotas_por_celda.get(
                step.celda_requerida_tipo.value, 0.0
            )
        candidates.append(
            _Candidate(
                lab=lab,
                throughput=throughput if throughput > 0 else 1e-6,
                cell_ids=cell_ids,
                tecnica_externa=tecnica_externa,
                utiliza_esclusa=exclusa_available,
                transfer_penalty_h=transfer_penalty,
                burocracia_penalty_h=burocracia_penalty,
                max_asignable=max_asignable,
                priority_weight=priority_weight,
            )
        )
    return candidates


def _calculate_lab_throughput(
    lab: Laboratorio, step: WorkflowStep
) -> Tuple[float, List[str], bool]:
    required_type = step.celda_requerida_tipo
    technique = step.tecnica
    cell_ids: List[str] = []
    throughput = 0.0
    tecnica_externa = False

    external_names = {name.lower() for name in lab.tecnicas_externas}
    tecnica_key = (technique.value if technique else step.operacion or "").lower()
    if tecnica_key and tecnica_key in external_names:
        tecnica_externa = True

    for cell in lab.hot_cells:
        if required_type and cell.tipo_funcional != required_type:
            continue
        candidate_caps = _matching_capabilities(cell, technique)
        if candidate_caps:
            for cap in candidate_caps:
                cycle_hours = (
                    cap.setup_horas_operador
                    + cap.run_horas_unattended
                    + cap.teardown_horas_operador
                )
                if cycle_hours <= 0:
                    cycle_hours = 1.0
                throughput += cell.capacidad_concurrente / cycle_hours
            cell_ids.append(cell.id)
        elif not technique and required_type and cell.capacidad_concurrente > 0:
            # Operation without catalog technique: approximate 8 h cycle.
            throughput += cell.capacidad_concurrente / 8.0
            cell_ids.append(cell.id)

    return throughput, cell_ids, tecnica_externa


def _matching_capabilities(
    cell: HotCell, technique: Optional[TechniqueType]
) -> List[TechniqueCapability]:
    if technique is None:
        return cell.tecnicas
    return [
        cap for cap in cell.tecnicas if cap.technique == technique and cap.permitida
    ]


def _compute_burocracia_penalty(lab: Laboratorio) -> float:
    if not lab.logistica:
        return 0.0
    dias = (
        lab.logistica.dias_burocracia_entrada
        + lab.logistica.dias_burocracia_salida
        + lab.logistica.enfriamiento_obligatorio_dias
    )
    if lab.logistica.requiere_reempacado_especial:
        dias += 7.0  # colas de desempaquetado especial
    return dias * 24.0


def _inner_transfer_penalty(lab: Laboratorio) -> float:
    """Approximate penalty when no esclusa is available."""

    if not lab.logistica:
        return 6.0  # regla práctica
    entrada = lab.logistica.dias_burocracia_entrada * 12.0
    salida = lab.logistica.dias_burocracia_salida * 12.0
    return max(entrada + salida, 6.0)


def _has_esclusa_between(
    lab: Laboratorio,
    prev_type: Optional[HotCellType],
    next_type: Optional[HotCellType],
) -> bool:
    if prev_type is None or next_type is None:
        return False
    target_ids = {cell.id for cell in lab.hot_cells if cell.tipo_funcional == next_type}
    if not target_ids:
        return False
    for cell in lab.hot_cells:
        if cell.tipo_funcional != prev_type:
            continue
        if not cell.conectada_por_esclusas:
            continue
        for adjacency in cell.adyacencias:
            if adjacency.cell_id in target_ids:
                return True
    return False


def _max_samples_for_lab(lab: Laboratorio, reglas: ReglasAsignacion) -> Optional[int]:
    limit = lab.max_muestras_totales_en_laboratorio
    if not lab.logistica:
        return limit
    envio_limit = lab.logistica.envio_max_muestras_por_tanda
    if envio_limit and reglas.max_tandas_por_lab.get(lab.id):
        tandas_max = reglas.max_tandas_por_lab[lab.id]
        shipment_cap = envio_limit * tandas_max
        limit = shipment_cap if limit is None else min(limit, shipment_cap)
    return limit


def _distribute(
    total_muestras: int,
    candidates: Sequence[_Candidate],
    reglas: ReglasAsignacion,
    max_iterations: int,
) -> Tuple[List[Tuple[_Candidate, int]], List[str]]:
    if total_muestras <= 0:
        return [], []
    if not candidates:
        return [], ["Sin candidatos para la asignación."]

    ordered = sorted(candidates, key=lambda c: c.score, reverse=True)
    total_score = sum(candidate.score for candidate in ordered) or len(ordered)
    allocations: Dict[str, int] = {}
    remaining = total_muestras

    for candidate in ordered:
        if remaining <= 0:
            break
        proportion = candidate.score / total_score if total_score else 1 / len(ordered)
        desired = max(1, int(round(total_muestras * proportion)))
        desired = min(desired, remaining)
        if candidate.max_asignable is not None:
            desired = min(desired, max(candidate.max_asignable - allocations.get(candidate.lab.id, 0), 0))
        allocations[candidate.lab.id] = desired
        remaining -= desired

    iteration = 0
    while remaining > 0 and iteration < max_iterations:
        iteration += 1
        for candidate in ordered:
            if remaining <= 0:
                break
            current = allocations.get(candidate.lab.id, 0)
            capacity = None
            if candidate.max_asignable is not None:
                capacity = candidate.max_asignable - current
            if capacity is not None and capacity <= 0:
                continue
            allocations[candidate.lab.id] = current + 1
            remaining -= 1
    warnings: List[str] = []
    if remaining > 0:
        warnings.append(
            f"No se pudieron asignar {remaining} muestras tras considerar límites actuales."
        )
    result = [(candidate, allocations.get(candidate.lab.id, 0)) for candidate in ordered]
    return result, warnings


def _compute_tandas(lab: Laboratorio, muestras: int) -> int:
    if muestras <= 0:
        return 0
    envio_limit = lab.logistica.envio_max_muestras_por_tanda if lab.logistica else None
    if not envio_limit or envio_limit <= 0:
        return 1
    return ceil(muestras / envio_limit)


__all__ = [
    "assign_samples",
    "assign_samples_with_ortools",
    "AssignmentResult",
    "StepAllocation",
    "LabAllocation",
]
