from __future__ import annotations

import json
from typing import Dict, List, Tuple

from django.db import transaction
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from app.engine.scheduler_fcfs import (
    LabGraph,
    Ruta,
    ScenarioDef,
    StationDef,
    planificar_fcfs,
)
from .models import Lab, LabUnit, RouteStep, StationLayout, Technique


def _technique_label(tech: Technique) -> str:
    return tech.technique or tech.tech_id or f"T-{tech.pk}"


def _grid_positions(n: int) -> List[Tuple[float, float]]:
    if n <= 0:
        return []
    cols = max(1, int(round(n ** 0.5)))
    spacing_x, spacing_y = 2.4, 1.6
    coords: List[Tuple[float, float]] = []
    for idx in range(n):
        row, col = divmod(idx, cols)
        coords.append((col * spacing_x, -row * spacing_y))
    return coords


def _lab_nodes_for_lab(lab: Lab) -> Tuple[List[Dict], bool]:
    layouts = {sl.station_name: sl for sl in lab.station_layouts.all()}
    units = (
        LabUnit.objects.filter(lab=lab)
        .select_related("technique")
        .order_by("technique__stage", "technique__tech_id")
    )
    capacities: Dict[str, int] = {}
    for unit in units:
        name = _technique_label(unit.technique)
        qty = max(1, unit.machines or 1)
        capacities[name] = capacities.get(name, 0) + qty

    node_names = sorted(set(capacities) | set(layouts))
    if not node_names:
        node_names = ["Station"]
        capacities["Station"] = 1

    autolayout = not layouts
    coords = {}
    if autolayout:
        for name, xy in zip(node_names, _grid_positions(len(node_names))):
            coords[name] = xy
    for name in node_names:
        if name in layouts:
            coords[name] = (layouts[name].pos_x, layouts[name].pos_y)
        elif name not in coords:
            coords[name] = (0.0, 0.0)

    nodes: List[Dict] = []
    for name in node_names:
        layout = layouts.get(name)
        cap = layout.capacity if layout else capacities.get(name, 1)
        nodes.append(
            {
                "id": name,
                "label": name,
                "x": coords[name][0],
                "y": coords[name][1],
                "capacity": max(1, cap or 1),
            }
        )
    return nodes, autolayout


def _collect_route_edges() -> List[Dict[str, str]]:
    edges = set()
    current_route = None
    buffer: List[str] = []
    steps = (
        RouteStep.objects.select_related("route", "technique")
        .order_by("route_id", "order")
    )
    for step in steps:
        route_id = step.route_id
        if route_id != current_route:
            buffer = []
            current_route = route_id
        label = _technique_label(step.technique)
        buffer.append(label)
        if len(buffer) >= 2:
            a, b = buffer[-2], buffer[-1]
            edges.add((a, b))
    return [{"source": a, "target": b} for a, b in sorted(edges)]


@require_http_methods(["GET", "POST"])
def lab_graph_view(request, lab_id: int):
    lab = get_object_or_404(Lab, pk=lab_id)
    if request.method == "GET":
        nodes, autolayout = _lab_nodes_for_lab(lab)
        return JsonResponse(
            {
                "nodes": nodes,
                "edges": _collect_route_edges(),
                "autolayout": autolayout,
            }
        )

    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Payload must be valid JSON.")

    nodes_payload = payload.get("nodes")
    if not isinstance(nodes_payload, list):
        return HttpResponseBadRequest("Field 'nodes' must be a list.")

    with transaction.atomic():
        for node in nodes_payload:
            name = node.get("id") or node.get("label")
            if not name:
                continue
            StationLayout.objects.update_or_create(
                lab=lab,
                station_name=name,
                defaults={
                    "pos_x": float(node.get("x", 0.0)),
                    "pos_y": float(node.get("y", 0.0)),
                    "capacity": max(1, int(node.get("capacity", 1))),
                },
            )

    nodes, _ = _lab_nodes_for_lab(lab)
    return JsonResponse(
        {
            "nodes": nodes,
            "edges": _collect_route_edges(),
            "autolayout": False,
        }
    )


def _build_lab_graph_from_nodes(
    lab: Lab, nodes: List[Dict[str, float]]
) -> LabGraph:
    if not nodes:
        raise ValueError("El laboratorio seleccionado no tiene estaciones declaradas.")
    estaciones = {
        node["id"]: StationDef(
            nombre=node["id"],
            n_celdas=max(1, int(node.get("capacity", 1))),
            xy=(float(node.get("x", 0.0)), float(node.get("y", 0.0))),
        )
        for node in nodes
    }
    return LabGraph(lab_id=str(lab.pk), estaciones=estaciones)


@require_http_methods(["POST"])
def schedule_fcfs_api(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Payload must be valid JSON.")

    lab_id = payload.get("lab_id")
    if not lab_id:
        return HttpResponseBadRequest("Field 'lab_id' is required.")
    lab = get_object_or_404(Lab, pk=lab_id)

    scenario_payload = payload.get("scenario") or {}
    lots_payload = scenario_payload.get("lots") or {}
    routes_payload = scenario_payload.get("routes") or {}
    if not lots_payload:
        return HttpResponseBadRequest("Escenario sin lotes definidos.")

    routes = {}
    for tipo, pasos in routes_payload.items():
        if not isinstance(pasos, list) or not pasos:
            return HttpResponseBadRequest(
                f"La ruta para '{tipo}' debe ser una lista de estaciones."
            )
        routes[tipo] = Ruta(tipo_muestra=tipo, pasos=pasos)
    missing_routes = [tipo for tipo in lots_payload if tipo not in routes]
    if missing_routes:
        return HttpResponseBadRequest(
            f"Faltan rutas para los tipos: {', '.join(missing_routes)}"
        )

    nodes, _ = _lab_nodes_for_lab(lab)
    try:
        lab_graph = _build_lab_graph_from_nodes(lab, nodes)
    except ValueError as exc:
        return HttpResponseBadRequest(str(exc))

    lotes: Dict[str, int] = {}
    for key, value in lots_payload.items():
        try:
            lotes[key] = int(value)
        except (TypeError, ValueError):
            return HttpResponseBadRequest(f"Cantidad de lote inválida para '{key}'.")

    scenario = ScenarioDef(
        nombre=scenario_payload.get("name") or "Escenario",
        lotes=lotes,
        rutas=routes,
    )
    durations_raw = payload.get("durations") or {}
    durations: Dict[str, Dict[str, float]] = {}
    for station, values in durations_raw.items():
        if not isinstance(values, dict):
            continue
        normalized: Dict[str, float] = {}
        for key, raw_value in values.items():
            try:
                normalized[key] = float(raw_value)
            except (TypeError, ValueError):
                continue
        if normalized:
            durations[station] = normalized
    t_transfer = float(payload.get("t_transfer", 0.0))

    try:
        result = planificar_fcfs(lab_graph, scenario, durations, t_transfer=t_transfer)
    except ValueError as exc:
        return HttpResponseBadRequest(str(exc))

    events = [
        {
            "sample": event.muestra,
            "type": event.tipo,
            "step": event.paso,
            "instance": event.instancia,
            "start_h": event.inicio_h,
            "end_h": event.fin_h,
            "wait_h": event.espera_h,
            "proc_h": event.proceso_h,
        }
        for event in result.eventos
    ]
    return JsonResponse(
        {
            "events": events,
            "makespan_h": result.makespan_h,
            "utilization": result.uso_por_instancia,
        }
    )


__all__ = ["lab_graph_view", "schedule_fcfs_api"]
