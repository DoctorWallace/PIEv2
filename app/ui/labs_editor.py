"""Wizard definitions to edit laboratories and their hot cells."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from pydantic import TypeAdapter, ValidationError

from app.domain.models import HotCellType, Laboratorio, TechniqueType

LAB_ADAPTER = TypeAdapter(Laboratorio)


@dataclass
class FieldDefinition:
    name: str
    label: str
    field_type: str
    required: bool = True
    options: Optional[Sequence[str]] = None
    help_text: str = ""
    repeatable: bool = False
    children: List["FieldDefinition"] = field(default_factory=list)


@dataclass
class WizardStepDefinition:
    step_id: str
    title: str
    description: str
    fields: List[FieldDefinition]


class LabsEditorWizard:
    """Simple data-driven wizard (4 steps)."""

    def __init__(self, lab: Optional[Laboratorio] = None):
        self._lab = lab
        self._steps = self._build_steps()

    def steps(self) -> List[WizardStepDefinition]:
        return self._steps

    def initial_state(self) -> Dict[str, Any]:
        return self._lab.to_dict() if self._lab else {"hot_cells": []}

    def apply_step(
        self, step_id: str, payload: Any, state: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        state = state or self.initial_state()
        if step_id == "general":
            state.update(payload)
        elif step_id == "hot_cells":
            state["hot_cells"] = payload
        elif step_id == "techniques":
            self._merge_techniques(state, payload)
        elif step_id == "connectivity":
            self._merge_connectivity(state, payload)
        else:
            raise ValueError(f"Paso desconocido: {step_id}")
        return state

    def finalize(self, state: Dict[str, Any]) -> Laboratorio:
        try:
            return LAB_ADAPTER.validate_python(state)
        except ValidationError as exc:  # pragma: no cover - runtime aid
            raise ValueError(f"Laboratorio inválido: {exc}") from exc

    def _build_steps(self) -> List[WizardStepDefinition]:
        technique_options = [tech.value for tech in TechniqueType]
        cell_type_options = [cell_type.value for cell_type in HotCellType]

        general_fields = [
            FieldDefinition("id", "ID", "text"),
            FieldDefinition("nombre", "Nombre", "text"),
            FieldDefinition("pais", "País (ISO-2)", "text"),
            FieldDefinition(
                "max_muestras_totales_en_laboratorio",
                "Max muestras simultáneas",
                "number",
                required=False,
            ),
            FieldDefinition(
                "logistica",
                "Parámetros logísticos",
                "group",
                required=False,
                children=[
                    FieldDefinition(
                        "envio_max_muestras_por_tanda",
                        "Máx. muestras/envío",
                        "number",
                        required=False,
                    ),
                    FieldDefinition(
                        "dias_burocracia_entrada",
                        "Burocracia entrada (días)",
                        "number",
                        required=False,
                    ),
                    FieldDefinition(
                        "dias_burocracia_salida",
                        "Burocracia salida (días)",
                        "number",
                        required=False,
                    ),
                    FieldDefinition(
                        "tiempo_transporte_horas",
                        "Transporte (h)",
                        "number",
                        required=False,
                    ),
                    FieldDefinition(
                        "enfriamiento_obligatorio_dias",
                        "Enfriamiento obligatorio (días)",
                        "number",
                        required=False,
                    ),
                ],
            ),
            FieldDefinition(
                "tecnicas_externas",
                "Técnicas externas",
                "multiselect",
                required=False,
                options=technique_options,
            ),
            FieldDefinition("notas", "Notas", "textarea", required=False),
        ]

        hot_cell_fields = [
            FieldDefinition("id", "ID celda", "text"),
            FieldDefinition("nombre", "Nombre", "text"),
            FieldDefinition(
                "tipo_funcional",
                "Tipo funcional",
                "select",
                options=cell_type_options,
            ),
            FieldDefinition(
                "capacidad_concurrente",
                "Capacidad concurrente",
                "number",
            ),
            FieldDefinition(
                "conectada_por_esclusas",
                "¿Tiene esclusas?",
                "checkbox",
                required=False,
            ),
        ]

        techniques_fields = [
            FieldDefinition(
                "cell_id",
                "Hot cell",
                "select",
                options=[],
            ),
            FieldDefinition(
                "technique",
                "Técnica",
                "select",
                options=technique_options,
            ),
            FieldDefinition(
                "setup_horas_operador",
                "Setup (h operador)",
                "number",
            ),
            FieldDefinition(
                "run_horas_unattended",
                "Run (h máquina)",
                "number",
            ),
            FieldDefinition(
                "teardown_horas_operador",
                "Teardown (h operador)",
                "number",
            ),
            FieldDefinition(
                "batch_size",
                "Batch size",
                "number",
                required=False,
            ),
            FieldDefinition(
                "cola_externa_requerida",
                "¿Cola externa?",
                "checkbox",
                required=False,
            ),
        ]

        connectivity_fields = [
            FieldDefinition(
                "origen",
                "Celda origen",
                "select",
                options=[],
            ),
            FieldDefinition(
                "destino",
                "Celda destino",
                "select",
                options=[],
            ),
            FieldDefinition(
                "penalizacion_horas",
                "Penalización (h)",
                "number",
                required=False,
            ),
            FieldDefinition(
                "esclusa",
                "¿Esclusa directa?",
                "checkbox",
                required=False,
            ),
        ]

        steps = [
            WizardStepDefinition(
                step_id="general",
                title="Datos generales",
                description="ID, país, límites y logística del laboratorio.",
                fields=general_fields,
            ),
            WizardStepDefinition(
                step_id="hot_cells",
                title="Hot cells",
                description="Definición de cada celda con capacidades básicas.",
                fields=[
                    FieldDefinition(
                        name="hot_cells",
                        label="Lista de celdas",
                        field_type="repeater",
                        children=hot_cell_fields,
                        repeatable=True,
                    )
                ],
            ),
            WizardStepDefinition(
                step_id="techniques",
                title="Técnicas internas",
                description="Asignación de técnicas y tiempos por celda.",
                fields=[
                    FieldDefinition(
                        name="capabilities",
                        label="Técnicas por celda",
                        field_type="repeater",
                        children=techniques_fields,
                        repeatable=True,
                    )
                ],
            ),
            WizardStepDefinition(
                step_id="connectivity",
                title="Conectividad / esclusas",
                description="Definir conexiones y penalizaciones de transferencia.",
                fields=[
                    FieldDefinition(
                        name="adyacencias",
                        label="Lista de adyacencias",
                        field_type="repeater",
                        children=connectivity_fields,
                        repeatable=True,
                    )
                ],
            ),
        ]
        return steps

    def _merge_techniques(self, state: Dict[str, Any], payload: List[Dict[str, Any]]) -> None:
        hot_cells = {cell["id"]: cell for cell in state.get("hot_cells", [])}
        for entry in payload:
            cell_id = entry.get("cell_id")
            if cell_id not in hot_cells:
                continue
            capabilities = hot_cells[cell_id].setdefault("tecnicas", [])
            capability = {
                "technique": entry["technique"],
                "permitida": True,
                "setup_horas_operador": float(entry.get("setup_horas_operador", 0.0)),
                "run_horas_unattended": float(entry.get("run_horas_unattended", 0.0)),
                "teardown_horas_operador": float(
                    entry.get("teardown_horas_operador", 0.0)
                ),
                "batch_size": entry.get("batch_size"),
                "cola_externa_requerida": bool(entry.get("cola_externa_requerida", False)),
            }
            capabilities.append(capability)

    def _merge_connectivity(self, state: Dict[str, Any], payload: List[Dict[str, Any]]) -> None:
        hot_cells = {cell["id"]: cell for cell in state.get("hot_cells", [])}
        for entry in payload:
            origen = entry.get("origen")
            destino = entry.get("destino")
            if origen not in hot_cells or destino not in hot_cells:
                continue
            penalizacion = float(entry.get("penalizacion_horas", 0.0))
            hot_cells[origen].setdefault("adyacencias", []).append(
                {
                    "cell_id": destino,
                    "penalizacion_horas_transferencia": penalizacion,
                }
            )
            if entry.get("esclusa"):
                hot_cells[origen]["conectada_por_esclusas"] = True


__all__ = ["LabsEditorWizard", "WizardStepDefinition", "FieldDefinition"]
