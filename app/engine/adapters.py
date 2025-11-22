"""Adapters that translate Django ORM structures into scheduler inputs."""

from __future__ import annotations

from typing import Dict, List, Tuple
import math

from app.catalog.durations import DEFAULT_OPERATION_DURATIONS
from planner.models import Lab, LabUnit, StationConnection, StationLayout, Technique

from .scheduler_fcfs import (
    Duraciones,
    LabGraph,
    Ruta,
    ScenarioDef,
    StationDef,
)


def lab_from_django(lab_model: Lab) -> LabGraph:
    """Build a LabGraph using LabUnit declarations and stored StationLayout data."""

    estaciones: Dict[str, StationDef] = {}

    unidades = list(
        LabUnit.objects.filter(lab=lab_model)
        .select_related("technique")
        .order_by("technique__stage", "technique__tech_id")
    )

    conteo: Dict[str, int] = {}
    if unidades:
        for unidad in unidades:
            label = _technique_label(unidad.technique)
            conteo[label] = conteo.get(label, 0) + max(1, unidad.machines or 0)
    else:
        # Fallback: assume at least one general-purpose station
        conteo[lab_model.name or "Lab"] = 1

    layouts = {
        layout.station_name: layout
        for layout in StationLayout.objects.filter(lab=lab_model)
    }

    conexiones = (
        StationConnection.objects.filter(lab=lab_model)
        .select_related("from_station", "to_station")
    )
    conn_names = {
        conn.from_station.station_name for conn in conexiones
    } | {conn.to_station.station_name for conn in conexiones}

    nombres = sorted(set(conteo.keys()) | set(layouts.keys()) | conn_names)
    coords = {name: coord for name, coord in zip(nombres, _grid_positions(len(nombres)))}
    for nombre in nombres:
        layout = layouts.get(nombre)
        n_celdas = conteo.get(nombre)
        if layout and layout.capacity:
            n_celdas = layout.capacity
        estaciones[nombre] = StationDef(
            nombre=nombre,
            n_celdas=max(1, n_celdas or 1),
            xy=(layout.pos_x, layout.pos_y) if layout else coords.get(nombre, (0.0, 0.0)),
        )

    # Conexiones entre estaciones para modelar tiempos de transferencia.
    transfer_map: Dict[Tuple[str, str], float] = {}
    for conn in conexiones:
        origen = conn.from_station.station_name
        destino = conn.to_station.station_name
        horas = 0.0 if conn.is_solidary else max(0.0, (conn.transfer_minutes or 0.0) / 60.0)
        transfer_map[(origen, destino)] = horas
        if getattr(conn, "bidirectional", True):
            transfer_map[(destino, origen)] = horas

    return LabGraph(lab_id=str(lab_model.pk), estaciones=estaciones, traslados=transfer_map)


def scenario_from_django(scenario_model, workflow_model=None) -> ScenarioDef:
    """Create a ScenarioDef from a Scenario and its associated workflow."""

    workflow = workflow_model or getattr(scenario_model, "route", None)
    if workflow is None:
        raise ValueError("El escenario no tiene una ruta o workflow asociado.")

    pasos = _extract_steps(workflow)
    if not pasos:
        raise ValueError("La ruta seleccionada no tiene pasos definidos.")

    tipo = scenario_model.name or "Escenario"
    lotes = {tipo: int(getattr(scenario_model, "n_samples", 0) or 0)}
    rutas = {tipo: Ruta(tipo_muestra=tipo, pasos=pasos)}
    return ScenarioDef(nombre=scenario_model.name or tipo, lotes=lotes, rutas=rutas)


def durations_from_catalog() -> Duraciones:
    """Convert catalog + technique data into the scheduler duration map."""

    out: Duraciones = {}
    catalog_defaults = {
        key: _operation_total(values) for key, values in DEFAULT_OPERATION_DURATIONS.items()
    }

    for tech in Technique.objects.all().only("technique", "tech_id", "duration_hr", "tech_type"):
        label = _technique_label(tech)
        base = float(tech.duration_hr or 0.0)
        if base <= 0:
            slug = _slugify(label)
            base = catalog_defaults.get(slug, 1.0)
        entry = {"default": max(base, 0.1)}
        if tech.tech_id:
            out[tech.tech_id] = dict(entry)
        out[label] = entry

    if not out:
        out["default"] = {"default": 1.0}

    for key, total in catalog_defaults.items():
        out.setdefault(key, {"default": max(total, 0.1)})

    return out


def _technique_label(technique: Technique) -> str:
    return technique.technique or technique.tech_id or f"T-{technique.pk}"


def _extract_steps(workflow) -> List[str]:
    pasos: List[str] = []
    related = getattr(workflow, "steps", None)
    if related is not None:
        for step in related.all().select_related("technique").order_by("order"):
            pasos.append(_technique_label(step.technique))
        return pasos

    process_steps = getattr(workflow, "processstep_set", None)
    if process_steps is not None:
        for step in process_steps.all().select_related("technique").order_by("order"):
            pasos.append(_technique_label(step.technique))
        return pasos
    return pasos


def _grid_positions(n: int) -> List[Tuple[float, float]]:
    if n <= 0:
        return []
    cols = max(1, math.ceil(math.sqrt(n)))
    spacing_x, spacing_y = 2.4, 1.6
    coords: List[Tuple[float, float]] = []
    for idx in range(n):
        fila, col = divmod(idx, cols)
        coords.append((col * spacing_x, -fila * spacing_y))
    return coords


def _slugify(value: str) -> str:
    ascii_value = value.lower().replace(" ", "_")
    replacements = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n"}
    for src, dst in replacements.items():
        ascii_value = ascii_value.replace(src, dst)
    return "".join(ch for ch in ascii_value if ch.isalnum() or ch == "_")


def _operation_total(values: Dict[str, float]) -> float:
    total = 0.0
    for key in ("setup_h", "run_h", "teardown_h"):
        val = values.get(key)
        if isinstance(val, (int, float)):
            total += float(val)
    return total or float(values.get("duration_hr", 1.0))


__all__ = [
    "lab_from_django",
    "scenario_from_django",
    "durations_from_catalog",
]
