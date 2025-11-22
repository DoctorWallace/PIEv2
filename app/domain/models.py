"""Core domain models for the PIE planner application.

These data classes describe laboratories, hot cells, workflows, and the
scenarios that combine them. They are intentionally serialization-friendly so
the UI and persistence layers can read/write JSON or YAML without custom glue.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Union


class TechniqueType(str, Enum):
    """Common PIE technique categories."""

    TENSION = "tension"
    FATIGA = "fatiga"
    TENACIDAD = "tenacidad"
    FCG = "fcg"  # crecimiento de grieta
    CHARPY = "charpy"
    MICROSCOPIA = "microscopia"
    OTROS = "otros"


class HotCellType(str, Enum):
    """Functional roles explicitly referenced in the requirements."""

    RECEPCION = "recepcion"
    MECANICA = "mecanica"
    METALOGRAFIA = "metalografia"
    MICROSCOPIA = "microscopia"
    ALMACEN = "almacen"


def _serialize_value(value: Any) -> Any:
    """Convert dataclasses/enums/collections into plain python primitives."""

    if value is None:
        return None
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return value.to_dict()  # type: ignore[attr-defined]
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, tuple):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_value(val) for key, val in value.items()}
    return value


class SerializableDataclass:
    """Mixin for dataclasses that need deterministic to_dict helpers."""

    def to_dict(self) -> Dict[str, Any]:
        return {
            field_.name: _serialize_value(getattr(self, field_.name))
            for field_ in fields(self)
        }


@dataclass
class AvailabilityWindow(SerializableDataclass):
    """Simple time window definition using ISO8601 strings."""

    start_iso: str
    end_iso: str
    timezone: Optional[str] = None
    notas: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AvailabilityWindow":
        return cls(
            start_iso=data["start_iso"],
            end_iso=data["end_iso"],
            timezone=data.get("timezone"),
            notas=data.get("notas"),
        )


@dataclass
class CellAdjacency(SerializableDataclass):
    """Directed adjacency with optional transfer penalty."""

    cell_id: str
    penalizacion_horas_transferencia: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CellAdjacency":
        return cls(
            cell_id=data["cell_id"],
            penalizacion_horas_transferencia=float(
                data.get("penalizacion_horas_transferencia", 0.0)
            ),
        )


@dataclass
class TechniqueCapability(SerializableDataclass):
    """Capabilities and timing parameters per technique within a hot cell."""

    technique: TechniqueType
    permitida: bool = True
    setup_horas_operador: float = 0.0
    run_horas_unattended: float = 0.0
    teardown_horas_operador: float = 0.0
    batch_size: Optional[int] = None
    batch_setup_horas_operador: float = 0.0
    throughput_diario_estimado: Optional[Dict[str, float]] = None
    cola_externa_requerida: bool = False
    notas: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechniqueCapability":
        technique_value = data.get("technique")
        if technique_value is None:
            raise ValueError("TechniqueCapability requiere el campo 'technique'")
        return cls(
            technique=TechniqueType(technique_value),
            permitida=bool(data.get("permitida", True)),
            setup_horas_operador=float(data.get("setup_horas_operador", 0.0)),
            run_horas_unattended=float(data.get("run_horas_unattended", 0.0)),
            teardown_horas_operador=float(data.get("teardown_horas_operador", 0.0)),
            batch_size=data.get("batch_size"),
            batch_setup_horas_operador=float(
                data.get("batch_setup_horas_operador", 0.0)
            ),
            throughput_diario_estimado=data.get("throughput_diario_estimado"),
            cola_externa_requerida=bool(data.get("cola_externa_requerida", False)),
            notas=data.get("notas"),
        )


@dataclass
class HotCell(SerializableDataclass):
    """Hot cell configuration, including connectivity and operational data."""

    id: str
    nombre: str
    tipo_funcional: HotCellType
    conectada_por_esclusas: bool = False
    adyacencias: List[CellAdjacency] = field(default_factory=list)
    capacidad_concurrente: int = 1
    tecnicas: List[TechniqueCapability] = field(default_factory=list)
    calendario: List[AvailabilityWindow] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HotCell":
        tipo = data.get("tipo_funcional")
        if not tipo:
            raise ValueError("HotCell requiere 'tipo_funcional'")
        return cls(
            id=data["id"],
            nombre=data.get("nombre", data["id"]),
            tipo_funcional=HotCellType(tipo),
            conectada_por_esclusas=bool(data.get("conectada_por_esclusas", False)),
            adyacencias=[
                CellAdjacency.from_dict(item) for item in data.get("adyacencias", [])
            ],
            capacidad_concurrente=int(data.get("capacidad_concurrente", 1)),
            tecnicas=[
                TechniqueCapability.from_dict(item)
                for item in data.get("tecnicas", [])
            ],
            calendario=[
                AvailabilityWindow.from_dict(item)
                for item in data.get("calendario", [])
            ],
        )


@dataclass
class LogisticaNormativa(SerializableDataclass):
    """Logistics and regulatory parameters attached to a laboratory."""

    envio_max_muestras_por_tanda: Optional[int] = None
    dias_burocracia_entrada: float = 0.0
    dias_burocracia_salida: float = 0.0
    tiempo_transporte_horas: float = 0.0
    enfriamiento_obligatorio_dias: float = 0.0
    requiere_reempacado_especial: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LogisticaNormativa":
        if data is None:
            return cls()
        return cls(
            envio_max_muestras_por_tanda=data.get("envio_max_muestras_por_tanda"),
            dias_burocracia_entrada=float(data.get("dias_burocracia_entrada", 0.0)),
            dias_burocracia_salida=float(data.get("dias_burocracia_salida", 0.0)),
            tiempo_transporte_horas=float(data.get("tiempo_transporte_horas", 0.0)),
            enfriamiento_obligatorio_dias=float(
                data.get("enfriamiento_obligatorio_dias", 0.0)
            ),
            requiere_reempacado_especial=bool(
                data.get("requiere_reempacado_especial", False)
            ),
        )


@dataclass
class Laboratorio(SerializableDataclass):
    """Laboratory definition holding multiple hot cells."""

    id: str
    nombre: str
    pais: str
    hot_cells: List[HotCell] = field(default_factory=list)
    max_muestras_totales_en_laboratorio: Optional[int] = None
    logistica: Optional[LogisticaNormativa] = None
    tecnicas_externas: List[str] = field(default_factory=list)
    notas: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Laboratorio":
        logistica_data = data.get("logistica")
        return cls(
            id=data["id"],
            nombre=data.get("nombre", data["id"]),
            pais=data["pais"],
            hot_cells=[HotCell.from_dict(item) for item in data.get("hot_cells", [])],
            max_muestras_totales_en_laboratorio=data.get(
                "max_muestras_totales_en_laboratorio"
            ),
            logistica=LogisticaNormativa.from_dict(logistica_data)
            if logistica_data
            else None,
            tecnicas_externas=data.get("tecnicas_externas", []),
            notas=data.get("notas"),
        )


@dataclass
class WorkflowStep(SerializableDataclass):
    """Single ordered step inside a workflow."""

    orden: int
    tecnica: Optional[TechniqueType] = None
    operacion: Optional[str] = None
    celda_requerida_tipo: Optional[HotCellType] = None
    preferencias_celda: List[str] = field(default_factory=list)
    penalizacion_transferencia_horas: float = 0.0
    param_overrides: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowStep":
        tecnica_val = data.get("tecnica")
        operacion_val = data.get("operacion")
        tecnica_enum: Optional[TechniqueType] = None
        operacion_final: Optional[str] = operacion_val
        if tecnica_val:
            try:
                tecnica_enum = TechniqueType(tecnica_val)
            except ValueError:
                # If the tecnica is not part of the enum, treat it as a free-form operation.
                operacion_final = tecnica_val
        return cls(
            orden=int(data["orden"]),
            tecnica=tecnica_enum,
            operacion=operacion_final,
            celda_requerida_tipo=HotCellType(data["celda_requerida_tipo"])
            if data.get("celda_requerida_tipo")
            else None,
            preferencias_celda=list(data.get("preferencias_celda", [])),
            penalizacion_transferencia_horas=float(
                data.get("penalizacion_transferencia_horas", 0.0)
            ),
            param_overrides=dict(data.get("param_overrides", {})),
        )


@dataclass
class Workflow(SerializableDataclass):
    """Ordered list of workflow steps."""

    id: str
    nombre: str
    steps: List[WorkflowStep] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Workflow":
        return cls(
            id=data["id"],
            nombre=data.get("nombre", data["id"]),
            steps=sorted(
                (WorkflowStep.from_dict(item) for item in data.get("steps", [])),
                key=lambda step: step.orden,
            ),
        )


@dataclass
class Muestra(SerializableDataclass):
    """Sample metadata and workflow reference."""

    id: str
    workflow_id: str
    tipo_material: Optional[str] = None
    actividad: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Muestra":
        return cls(
            id=data["id"],
            workflow_id=data["workflow_id"],
            tipo_material=data.get("tipo_material"),
            actividad=data.get("actividad"),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class Lote(SerializableDataclass):
    """Grouping of samples that travel together."""

    id: str
    muestra_ids: List[str]
    laboratorio_destino_id: Optional[str] = None
    requiere_desempaquetado_largo: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Lote":
        return cls(
            id=data["id"],
            muestra_ids=list(data.get("muestra_ids", [])),
            laboratorio_destino_id=data.get("laboratorio_destino_id"),
            requiere_desempaquetado_largo=bool(
                data.get("requiere_desempaquetado_largo", False)
            ),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class ReglasAsignacion(SerializableDataclass):
    """Assignment rules for a scenario."""

    objetivo: str = "minimizar_makespan"
    cuotas_por_lab: Dict[str, float] = field(default_factory=dict)
    cuotas_por_celda: Dict[str, float] = field(default_factory=dict)
    evitar_tecnicas_externas: bool = True
    max_tandas_por_lab: Dict[str, int] = field(default_factory=dict)
    penalizaciones_personalizadas_horas: Dict[str, float] = field(
        default_factory=dict
    )

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "ReglasAsignacion":
        if data is None:
            return cls()
        return cls(
            objetivo=data.get("objetivo", "minimizar_makespan"),
            cuotas_por_lab=dict(data.get("cuotas_por_lab", {})),
            cuotas_por_celda=dict(data.get("cuotas_por_celda", {})),
            evitar_tecnicas_externas=bool(data.get("evitar_tecnicas_externas", True)),
            max_tandas_por_lab=dict(data.get("max_tandas_por_lab", {})),
            penalizaciones_personalizadas_horas=dict(
                data.get("penalizaciones_personalizadas_horas", {})
            ),
        )


@dataclass
class Escenario(SerializableDataclass):
    """Top-level planning scenario."""

    id: str
    nombre: str
    total_muestras: int
    workflow_id: str
    laboratorios_permitidos: List[str] = field(default_factory=list)
    lotes: List[Lote] = field(default_factory=list)
    reglas_asignacion: ReglasAsignacion = field(default_factory=ReglasAsignacion)
    calendario_global: List[AvailabilityWindow] = field(default_factory=list)
    matriz_costes_por_pais: Dict[str, Dict[str, float]] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Escenario":
        return cls(
            id=data["id"],
            nombre=data.get("nombre", data["id"]),
            total_muestras=int(data.get("total_muestras", 0)),
            workflow_id=data["workflow_id"],
            laboratorios_permitidos=list(data.get("laboratorios_permitidos", [])),
            lotes=[Lote.from_dict(item) for item in data.get("lotes", [])],
            reglas_asignacion=ReglasAsignacion.from_dict(data.get("reglas_asignacion")),
            calendario_global=[
                AvailabilityWindow.from_dict(item)
                for item in data.get("calendario_global", [])
            ],
            matriz_costes_por_pais=dict(data.get("matriz_costes_por_pais", {})),
        )


__all__ = [
    "TechniqueType",
    "HotCellType",
    "AvailabilityWindow",
    "CellAdjacency",
    "TechniqueCapability",
    "HotCell",
    "LogisticaNormativa",
    "Laboratorio",
    "WorkflowStep",
    "Workflow",
    "Muestra",
    "Lote",
    "ReglasAsignacion",
    "Escenario",
]
