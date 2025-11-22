from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import Technique, Route, RouteStep, HotCellConfig, Scenario
from .services.time_engine import compute_route, estimate_cells_needed

def route_builder(request):
    techniques = Technique.objects.all()
    stages = sorted(set(t.stage for t in techniques), key=lambda s: s.split('.')[0])
    route = None
    steps = []
    if request.method == "POST":
        # Crear/actualizar ruta
        name = request.POST.get("route_name","Ruta sin nombre")
        ids_order = request.POST.getlist("selected_ids[]")  # desde JS (drag&drop)
        route, _ = Route.objects.get_or_create(name=name)
        RouteStep.objects.filter(route=route).delete()
        order = 0
        for tid in ids_order:
            tech = Technique.objects.get(pk=int(tid)) if tid.isdigit() else Technique.objects.get(tech_id=tid)
            bsize = int(request.POST.get(f"batch_{tid}", "1"))
            ufrac = float(request.POST.get(f"unatt_{tid}", "0"))
            RouteStep.objects.create(route=route, technique=tech, order=order, batch_size=bsize, unattended_frac=ufrac)
            order += 1
        return redirect("planner:route_builder")

    if route:
        steps = route.steps.select_related("technique").all()
    return render(request, "planner/route_builder.html", {
        "techniques": techniques,
        "stages": stages,
    })

def scenario_compare(request):
    routes = Route.objects.all()
    cells = HotCellConfig.objects.all()
    results = []
    if request.method == "POST":
        route_id = int(request.POST["route_id"])
        n_samples = int(request.POST["n_samples"])
        sel_cells = request.POST.getlist("cell_ids")
        route = get_object_or_404(Route, pk=route_id)
        steps = route.steps.select_related("technique").all()
        rows, totals = compute_route(steps, n_samples)
        for cid in sel_cells:
            cfg = get_object_or_404(HotCellConfig, pk=int(cid))
            needed = estimate_cells_needed(totals["hotcell_hr"], cfg.annual_available_hr)
            results.append({
                "cell_name": cfg.name,
                "annual_hr": cfg.annual_available_hr,
                "calendar_hr": round(totals["calendar_hr"],2),
                "hotcell_hr": round(totals["hotcell_hr"],2),
                "operator_hr": round(totals["operator_hr"],2),
                "cells_needed": round(needed,2),
            })
        return render(request, "planner/scenario_compare.html", {
            "routes": routes, "cells": cells, "results": results, "detail": rows, "n_samples": n_samples
        })
    return render(request, "planner/scenario_compare.html", {"routes": routes, "cells": cells})
