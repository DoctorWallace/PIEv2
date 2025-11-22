"""Deterministic FCFS scheduler used for fast feasibility checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import heapq


Duraciones = Dict[str, Dict[str, float]]


@dataclass
class StationDef:
    """Station metadata used by the deterministic scheduler."""

    nombre: str
    n_celdas: int
    xy: Tuple[float, float]


@dataclass
class LabGraph:
    """Graph-like definition of a lab layout."""

    lab_id: str
    estaciones: Dict[str, StationDef]
    traslados: Dict[Tuple[str, str], float] = field(default_factory=dict)

    def instancias_por_estacion(self) -> Dict[str, List[str]]:
        """Expand each station into physical cell identifiers."""

        out: Dict[str, List[str]] = {}
        for key, st in self.estaciones.items():
            n = max(1, st.n_celdas)
            out[key] = [f"{key}#{i + 1}" for i in range(n)]
        return out


@dataclass
class Ruta:
    """Processing route for a given sample type."""

    tipo_muestra: str
    pasos: List[str]


@dataclass
class ScenarioDef:
    """Scenario definition consumed by the FCFS scheduler."""

    nombre: str
    lotes: Dict[str, int]  # tipo -> número de muestras
    rutas: Dict[str, Ruta]  # tipo -> ruta


@dataclass(order=True)
class _QueueItem:
    """Entry in the ready queue sorted by availability."""

    t_listo: float
    seq: int
    sid: str = field(compare=False)


@dataclass
class _Muestra:
    """Internal mutable state per sample instance."""

    sid: str
    tipo: str
    ruta: Ruta
    idx: int = 0
    t_listo: float = 0.0


@dataclass
class ScheduleEvent:
    """Single processed operation."""

    muestra: str
    tipo: str
    paso: str
    instancia: str
    inicio_h: float
    fin_h: float
    espera_h: float
    proceso_h: float


@dataclass
class ScheduleResult:
    """Summary returned by the deterministic scheduler."""

    eventos: List[ScheduleEvent]
    makespan_h: float
    uso_por_instancia: Dict[str, float]
    asignaciones: List[Dict[str, object]] = field(default_factory=list)


def planificar_fcfs(
    lab: LabGraph,
    escenario: ScenarioDef,
    duraciones: Duraciones,
    t_transfer: float = 0.0,
) -> ScheduleResult:
    """Plan scenario execution with FCFS and unit-capacity cells."""

    instancias = lab.instancias_por_estacion()
    t_disp = {inst: 0.0 for est in instancias for inst in instancias[est]}
    heap: List[_QueueItem] = []
    asignaciones: List[Dict[str, object]] = []
    muestras: Dict[str, _Muestra] = {}
    seq = 0

    for tipo, n in escenario.lotes.items():
        ruta = escenario.rutas.get(tipo)
        if ruta is None:
            raise ValueError(f"No hay ruta definida para el tipo '{tipo}'")
        for i in range(n):
            sid = f"{tipo[:3].upper()}-{i + 1:03d}"
            m = _Muestra(sid=sid, tipo=tipo, ruta=ruta)
            muestras[sid] = m
            heapq.heappush(heap, _QueueItem(0.0, seq, sid))
            seq += 1

    eventos: List[ScheduleEvent] = []
    uso: Dict[str, float] = {key: 0.0 for key in t_disp.keys()}

    while heap:
        item = heapq.heappop(heap)
        muestra = muestras[item.sid]
        if muestra.idx >= len(muestra.ruta.pasos):
            continue
        paso = muestra.ruta.pasos[muestra.idx]
        celdas = instancias.get(paso, [])
        if not celdas:
            raise ValueError(f"No hay celdas definidas para la estación '{paso}'")
        instancia = min(celdas, key=lambda inst: t_disp[inst])
        inicio = max(muestra.t_listo, t_disp[instancia])

        dmap = duraciones.get(paso, {})
        dur = float(dmap.get(muestra.tipo, dmap.get("default", 1.0)))
        fin = inicio + max(0.0, dur)
        siguiente_transfer = 0.0
        if muestra.idx + 1 < len(muestra.ruta.pasos):
            siguiente = muestra.ruta.pasos[muestra.idx + 1]
            siguiente_transfer = transfer_time_between(lab, paso, siguiente, t_transfer)

        eventos.append(
            ScheduleEvent(
                muestra=muestra.sid,
                tipo=muestra.tipo,
                paso=paso,
                instancia=instancia,
                inicio_h=inicio,
                fin_h=fin,
                espera_h=max(0.0, inicio - muestra.t_listo),
                proceso_h=max(0.0, dur),
            )
        )
        # Mantener una lista estructurada de asignaciones para vistas/API.
        asignaciones.append(
            {
                "sample_id": muestra.sid,
                "tipo": muestra.tipo,
                "paso": paso,
                "instancia": instancia,
                "inicio_h": inicio,
                "fin_h": fin,
            }
        )

        t_disp[instancia] = fin
        uso[instancia] += max(0.0, dur)
        muestra.t_listo = fin + max(0.0, siguiente_transfer)
        muestra.idx += 1
        if muestra.idx < len(muestra.ruta.pasos):
            heapq.heappush(heap, _QueueItem(muestra.t_listo, seq, muestra.sid))
            seq += 1

    makespan = max([e.fin_h for e in eventos], default=0.0)
    return ScheduleResult(
        eventos=eventos,
        makespan_h=makespan,
        uso_por_instancia=uso,
        asignaciones=asignaciones,
    )


def transfer_time_between(lab: LabGraph, origen: str, destino: str, default: float) -> float:
    """Resolve transfer time between two stations using the graph mapping.

    Cuando no hay conexión definida, se usa el valor por defecto (t_transfer).
    """

    transfer = default
    if lab and getattr(lab, "traslados", None):
        transfer = lab.traslados.get((origen, destino), lab.traslados.get((destino, origen), default))
    try:
        return max(0.0, float(transfer))
    except Exception:
        return max(0.0, default)


__all__ = [
    "Duraciones",
    "StationDef",
    "LabGraph",
    "Ruta",
    "ScenarioDef",
    "ScheduleEvent",
    "ScheduleResult",
    "transfer_time_between",
    "planificar_fcfs",
]
