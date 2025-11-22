"""Workflow editor configuration used by front-end clients."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from pydantic import TypeAdapter, ValidationError

from app.domain.models import HotCellType, TechniqueType, Workflow, WorkflowStep

WORKFLOW_ADAPTER = TypeAdapter(Workflow)


@dataclass
class StepField:
    name: str
    label: str
    field_type: str
    required: bool = True
    options: Optional[List[str]] = None
    help_text: str = ""


@dataclass
class WorkflowEditorConfig:
    allow_drag_drop: bool
    fields: List[StepField]
    extra_columns: List[str] = field(default_factory=list)


class WorkflowEditor:
    """Stateful helper to build/edit workflows."""

    def __init__(self, workflow: Optional[Workflow] = None):
        self._workflow = workflow
        self._config = self._build_config()

    def config(self) -> WorkflowEditorConfig:
        return self._config

    def initial_state(self) -> Dict[str, Any]:
        return self._workflow.to_dict() if self._workflow else {"steps": []}

    def push_step(self, state: Dict[str, Any], step_payload: Dict[str, Any]) -> Dict[str, Any]:
        steps = state.setdefault("steps", [])
        steps.append(step_payload)
        return state

    def reorder_steps(self, state: Dict[str, Any], new_order: List[int]) -> Dict[str, Any]:
        steps = state.get("steps", [])
        if len(steps) != len(new_order):
            raise ValueError("new_order debe cubrir todos los pasos")
        reordered = [None] * len(new_order)
        for idx, new_position in enumerate(new_order):
            reordered[new_position] = steps[idx]
        state["steps"] = reordered
        return state

    def finalize(self, state: Dict[str, Any]) -> Workflow:
        try:
            validated = WORKFLOW_ADAPTER.validate_python(state)
        except ValidationError as exc:
            raise ValueError(f"Workflow inválido: {exc}") from exc
        # Normaliza orden
        for index, step in enumerate(validated.steps, start=1):
            step.orden = index
        return validated

    def _build_config(self) -> WorkflowEditorConfig:
        technique_options = [tech.value for tech in TechniqueType]
        cell_type_options = [cell.value for cell in HotCellType]
        fields = [
            StepField("orden", "Orden", "number"),
            StepField(
                "tecnica",
                "Técnica",
                "select",
                required=False,
                options=technique_options,
                help_text="Dejar vacío si es operación auxiliar.",
            ),
            StepField(
                "operacion",
                "Operación",
                "text",
                required=False,
                help_text="Nombre libre (p.ej. limpieza ultrasónica).",
            ),
            StepField(
                "celda_requerida_tipo",
                "Tipo de celda",
                "select",
                required=False,
                options=cell_type_options,
            ),
            StepField(
                "preferencias_celda",
                "Preferencias de celda",
                "text",
                required=False,
                help_text="IDs separadas por coma.",
            ),
            StepField(
                "penalizacion_transferencia_horas",
                "Penalización transferencia (h)",
                "number",
                required=False,
            ),
            StepField(
                "param_overrides",
                "Overrides (JSON)",
                "textarea",
                required=False,
                help_text="Clave-valor para ajustar tiempos del catálogo.",
            ),
        ]
        return WorkflowEditorConfig(
            allow_drag_drop=True,
            fields=fields,
            extra_columns=["tecnica", "celda_requerida_tipo", "penalizacion_transferencia_horas"],
        )


def parse_preferences(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def build_step_payload(**kwargs: Any) -> Dict[str, Any]:
    """Helper to build a step dict ready for Workflow.from_dict."""

    payload = dict(kwargs)
    if isinstance(payload.get("tecnica"), TechniqueType):
        payload["tecnica"] = payload["tecnica"].value
    if isinstance(payload.get("celda_requerida_tipo"), HotCellType):
        payload["celda_requerida_tipo"] = payload["celda_requerida_tipo"].value
    prefs = payload.get("preferencias_celda")
    if isinstance(prefs, str):
        payload["preferencias_celda"] = parse_preferences(prefs)
    return payload


__all__ = ["WorkflowEditor", "WorkflowEditorConfig", "StepField", "build_step_payload"]
