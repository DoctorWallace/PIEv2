from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.forms import modelformset_factory
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count, Max
from django.utils.text import slugify
from collections import defaultdict
from typing import List
import csv
import json
import pandas as pd
import numpy as np
import math
from io import BytesIO, StringIO
from .models import (
    Technique, Route, RouteStep, HotCellConfig, Scenario,
    Lab, LabUnit, StationLayout, StationConnection, WorkCell, Cell, ProcessPlan, ProcessStep, SampleBatch,
    SampleSchedule, SchedulingResult, TimeCalculation, TimeCalculationDetail,
    TimeRoute, TimeRouteStep, Allocation, Coverage, Changeover, Transport,
    Logistics, Resource, Property, Weight, Synergy, CalculationResult, HotCell,
    StageDefinition, AllocationRoute, AllocationStep,
)
from .forms import (
    TechniqueForm,
    LabForm,
    LabUnitForm,
    ScenarioForm,
    AllocationForm,
    PropertyForm,
    CoverageForm,
    SynergyForm,
    LogisticsForm,
    WeightForm,
    CalculationForm,
    AllocationRouteForm,
    AllocationStepForm,
    WorkCellFormSet,
    LabHotCellFormSet,
    ProcessPlanForm,
    ProcessStepForm,
    SampleBatchForm,
    SchedulingForm,
    ResourceForm,
    CellForm,
    HotCellForm,
    TimeRouteForm,
    TimeCalculationParametersForm,
    TimeRouteBuilderForm,
    StageDefinitionForm,
)
from .calculations import PIEPlannerCalculator
from .scheduler import PIEScheduler, SchedulingAnalyzer
from app.engine.adapters import (
    lab_from_django,
    scenario_from_django,
    durations_from_catalog,
    _grid_positions,
    _technique_label,
)
from app.engine.scheduler_fcfs import ScheduleEvent, planificar_fcfs
from app.engine.viz import draw_lab_png, draw_gantt_png, to_base64_png


class DashboardView(ListView):
    """Main dashboard view"""
    template_name = 'planner/dashboard.html'
    context_object_name = 'scenarios'
    
    def get_queryset(self):
        return Scenario.objects.all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['techniques_count'] = Technique.objects.count()
        context['labs_count'] = Lab.objects.count()
        context['scenarios_count'] = Scenario.objects.count()
        context['recent_results'] = CalculationResult.objects.all()[:5]
        return context


def demo_english_view(request):
    """Demonstration view in English"""
    return render(request, 'planner/demo_english.html')


def about_view(request):
    """PIE Planner v1.0 overview/help page (English)."""

    return render(request, 'planner/about.html', {"app_name": "PIE Planner v1.0"})


# Views for Techniques
class TechniqueListView(ListView):
    model = Technique
    template_name = 'planner/technique_list.html'
    context_object_name = 'techniques'

    def get_queryset(self):
        return Technique.objects.all().order_by('stage', 'technique')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        techniques = list(context.get('techniques', []))
        stage_lookup = defaultdict(list)

        for technique in techniques:
            stage_name = (technique.stage or "Unassigned stage").strip()
            if not stage_name:
                stage_name = "Unassigned stage"
            stage_lookup[stage_name].append(technique)

        stage_groups = []
        predefined_stages = StageDefinition.ordered_names()
        used_stage_names = set()

        for index, stage_name in enumerate(predefined_stages):
            stage_techniques = stage_lookup.get(stage_name, [])
            stage_groups.append({
                "name": stage_name,
                "slug": slugify(stage_name) or f"stage-{index}",
                "techniques": stage_techniques,
                "count": len(stage_techniques),
            })
            used_stage_names.add(stage_name)

        extra_stages = [
            name for name in stage_lookup.keys()
            if name not in used_stage_names
        ]

        for offset, stage_name in enumerate(sorted(extra_stages, key=lambda name: name.lower()), start=len(stage_groups)):
            stage_techniques = stage_lookup[stage_name]
            stage_groups.append({
                "name": stage_name,
                "slug": slugify(stage_name) or f"stage-{offset}",
                "techniques": stage_techniques,
                "count": len(stage_techniques),
            })

        context['techniques'] = techniques
        context['stage_groups'] = stage_groups
        context['total_techniques'] = len(techniques)
        return context


class TechniqueCreateView(CreateView):
    model = Technique
    form_class = TechniqueForm
    template_name = 'planner/technique_form.html'
    success_url = reverse_lazy('planner:technique_list')


class TechniqueUpdateView(UpdateView):
    model = Technique
    form_class = TechniqueForm
    template_name = 'planner/technique_form.html'
    success_url = reverse_lazy('planner:technique_list')


class TechniqueDeleteView(DeleteView):
    model = Technique
    template_name = 'planner/technique_confirm_delete.html'
    success_url = reverse_lazy('planner:technique_list')


# Views for Labs
class LabListView(ListView):
    model = Lab
    template_name = 'planner/lab_list.html'
    context_object_name = 'labs'
    paginate_by = 20


class LabCreateView(CreateView):
    model = Lab
    form_class = LabForm
    template_name = 'planner/lab_form.html'
    success_url = reverse_lazy('planner:lab_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        formset = kwargs.get('workcell_formset')
        parent = getattr(self, 'object', None)
        if parent and parent.pk:
            parent.sync_workcells_from_counts()
        if formset is None:
            if self.request.POST and parent and parent.pk:
                formset = WorkCellFormSet(self.request.POST, instance=parent)
            elif parent and parent.pk:
                formset = WorkCellFormSet(instance=parent)
            else:
                formset = None
        context['workcell_formset'] = formset
        return context

    def form_valid(self, form):
        self.object = form.save()
        # Sincroniza la cantidad de celdas físicas según los contadores del laboratorio.
        self.object.sync_workcells_from_counts()
        formset = None
        if self.request.POST and self.object.pk:
            formset = WorkCellFormSet(self.request.POST, instance=self.object)
        if formset is None or formset.is_valid():
            if formset:
                formset.save()
            messages.success(self.request, "Laboratorio guardado con sus celdas.")
            return redirect(self.success_url)
        return self.render_to_response(self.get_context_data(form=form, workcell_formset=formset))


class LabUpdateView(UpdateView):
    model = Lab
    form_class = LabForm
    template_name = 'planner/lab_form.html'
    success_url = reverse_lazy('planner:lab_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        formset = kwargs.get('workcell_formset')
        parent = getattr(self, 'object', None) or Lab()
        parent.sync_workcells_from_counts()
        if formset is None:
            if self.request.POST:
                formset = WorkCellFormSet(self.request.POST, instance=parent)
            else:
                formset = WorkCellFormSet(instance=parent)
        context['workcell_formset'] = formset
        return context

    def form_valid(self, form):
        self.object = form.save()
        # Asegura que el número de WorkCell coincide con los contadores antes de editar técnicas/posiciones.
        self.object.sync_workcells_from_counts()
        formset = WorkCellFormSet(self.request.POST, instance=self.object)
        if formset.is_valid():
            formset.save()
            messages.success(self.request, "Laboratorio actualizado con sus celdas.")
            return redirect(self.success_url)
        return self.render_to_response(self.get_context_data(form=form, workcell_formset=formset))


class LabDeleteView(DeleteView):
    model = Lab
    template_name = 'planner/lab_confirm_delete.html'
    success_url = reverse_lazy('planner:lab_list')


class LabLayoutEditorView(View):
    """Numeric editor for station layout tied to StationLayout records."""

    template_name = "planner/lab_layout_editor.html"
    connection_formset_cls = modelformset_factory(
        StationConnection,
        fields=[
            "from_station",
            "to_station",
            "bidirectional",
            "is_solidary",
            "transfer_minutes",
            "notes",
        ],
        extra=1,
        can_delete=True,
        widgets={
            "transfer_minutes": forms.NumberInput(attrs={"step": "1", "min": "0"}),
            "notes": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
        },
    )

    def _station_counts(self, lab: Lab):
        # Reutilizamos las mismas etiquetas de técnica que el adaptador del scheduler.
        unidades = (
            LabUnit.objects.filter(lab=lab)
            .select_related("technique")
            .order_by("technique__stage", "technique__tech_id")
        )
        conteo = {}
        if unidades:
            for unidad in unidades:
                label = _technique_label(unidad.technique)
                conteo[label] = conteo.get(label, 0) + max(1, unidad.machines or 0)
        else:
            conteo[lab.name or f"Lab-{lab.pk}"] = 1
        return conteo

    def _ensure_layouts(self, lab: Lab):
        conteo = self._station_counts(lab)
        existing = {
            layout.station_name: layout
            for layout in StationLayout.objects.filter(lab=lab)
        }
        station_names = sorted(conteo.keys())
        defaults = {
            name: coord
            for name, coord in zip(station_names, _grid_positions(len(station_names)))
        }
        for name in station_names:
            layout = existing.get(name)
            if layout is None:
                # Creamos layouts en una rejilla básica para que siempre haya algo que mostrar.
                pos_x, pos_y = defaults.get(name, (0.0, 0.0))
                layout = StationLayout.objects.create(
                    lab=lab,
                    station_name=name,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    capacity=max(1, conteo.get(name, 1)),
                )
                existing[name] = layout
            elif layout.capacity <= 0 and conteo.get(name):
                layout.capacity = max(1, conteo[name])
                layout.save(update_fields=["capacity"])
        return list(StationLayout.objects.filter(lab=lab).order_by("station_name"))

    def _ensure_workcells(self, lab: Lab):
        # Crea celdas físicas en base a los contadores declarados en el Lab.
        lab.sync_workcells_from_counts()
        return list(lab.workcells.order_by("name"))

    def _connection_formset(self, lab: Lab, data=None):
        formset = self.connection_formset_cls(
            data=data,
            queryset=StationConnection.objects.filter(lab=lab).select_related(
                "from_station", "to_station"
            ),
            prefix="conn",
        )
        station_qs = StationLayout.objects.filter(lab=lab)
        for form in formset.forms:
            form.fields["from_station"].queryset = station_qs
            form.fields["to_station"].queryset = station_qs
        return formset

    def _build_preview(self, layouts, scale: float = 80.0):
        if not layouts:
            return []
        min_x = min(layout.pos_x for layout in layouts)
        min_y = min(layout.pos_y for layout in layouts)
        offset_x = -min_x if min_x < 0 else 0.0
        offset_y = -min_y if min_y < 0 else 0.0
        preview = []
        for layout in layouts:
            preview.append(
                {
                    "id": layout.pk,
                    "name": layout.station_name,
                    "capacity": layout.capacity,
                    "left": (layout.pos_x + offset_x) * scale,
                    "top": (-layout.pos_y + offset_y) * scale,
                }
            )
        return preview

    def _build_workcell_preview(self, workcells, scale: float = 1.0):
        preview = []
        for cell in workcells:
            preview.append(
                {
                    "id": cell.pk,
                    "name": cell.name,
                    "level": cell.radiation_level.lower(),
                    "left": cell.pos_x * scale,
                    "top": cell.pos_y * scale,
                }
            )
        return preview

    def get(self, request, pk):
        lab = get_object_or_404(Lab, pk=pk)
        layouts = self._ensure_layouts(lab)
        workcells = self._ensure_workcells(lab)
        formset = self._connection_formset(lab)
        context = {
            "lab": lab,
            "layouts": layouts,
            "workcells": workcells,
            "preview_items": self._build_preview(layouts),
            "workcell_preview": self._build_workcell_preview(workcells),
            "connection_formset": formset,
        }
        return render(request, self.template_name, context)

    def post(self, request, pk):
        lab = get_object_or_404(Lab, pk=pk)
        layouts = self._ensure_layouts(lab)
        workcells = self._ensure_workcells(lab)
        formset = self._connection_formset(lab, request.POST)

        updates = []
        invalid = []
        for layout in layouts:
            pos_x_raw = request.POST.get(f"pos_x_{layout.pk}")
            pos_y_raw = request.POST.get(f"pos_y_{layout.pk}")
            cap_raw = request.POST.get(f"capacity_{layout.pk}")
            try:
                pos_x = float(pos_x_raw)
                pos_y = float(pos_y_raw)
            except (TypeError, ValueError):
                invalid.append(layout.station_name)
                continue
            capacity = layout.capacity
            if cap_raw:
                try:
                    capacity = max(1, int(cap_raw))
                except (TypeError, ValueError):
                    invalid.append(layout.station_name)
                    continue
            updates.append((layout, pos_x, pos_y, capacity))

        if invalid:
            messages.error(
                request,
                f"No se pudo guardar la posici\u00f3n para: {', '.join(sorted(set(invalid)))}.",
            )
            for layout, pos_x, pos_y, capacity in updates:
                layout.pos_x = pos_x
                layout.pos_y = pos_y
                layout.capacity = capacity
        else:
            conn_invalid = False
            if formset.is_valid():
                conexiones = formset.save(commit=False)
                for to_delete in formset.deleted_objects:
                    to_delete.delete()
                for conn in conexiones:
                    conn.lab = lab
                    if conn.is_solidary:
                        conn.transfer_minutes = 0.0
                    conn.transfer_minutes = max(0.0, conn.transfer_minutes or 0.0)
                    conn.save()
            else:
                conn_invalid = True
                messages.error(
                    request,
                    "Revisa los datos de las conexiones entre estaciones.",
                )
            for layout, pos_x, pos_y, capacity in updates:
                layout.pos_x = pos_x
                layout.pos_y = pos_y
                layout.capacity = capacity
                layout.save()
            for cell in workcells:
                wc_x = request.POST.get(f"wc_pos_x_{cell.pk}")
                wc_y = request.POST.get(f"wc_pos_y_{cell.pk}")
                try:
                    cell.pos_x = float(wc_x) if wc_x is not None else cell.pos_x
                    cell.pos_y = float(wc_y) if wc_y is not None else cell.pos_y
                    cell.save()
                except (TypeError, ValueError):
                    invalid.append(cell.name)
            if invalid:
                messages.error(
                    request,
                    f"Revisa coordenadas de celdas: {', '.join(sorted(set(invalid)))}.",
                )
            elif not conn_invalid:
                messages.success(request, "Layout del laboratorio actualizado.")
                return redirect("planner:lab_layout_editor", pk=lab.pk)

        context = {
            "lab": lab,
            "layouts": layouts,
            "workcells": workcells,
            "preview_items": self._build_preview(layouts),
            "workcell_preview": self._build_workcell_preview(workcells),
            "connection_formset": formset,
        }
        return render(request, self.template_name, context)


# Views for Scenarios
class ScenarioListView(ListView):
    model = Scenario
    template_name = 'planner/scenario_list.html'
    context_object_name = 'scenarios'
    paginate_by = 20


class ScenarioCreateView(CreateView):
    model = Scenario
    form_class = ScenarioForm
    template_name = 'planner/scenario_form.html'
    success_url = reverse_lazy('planner:scenario_list')


class ScenarioUpdateView(UpdateView):
    model = Scenario
    form_class = ScenarioForm
    template_name = 'planner/scenario_form.html'
    success_url = reverse_lazy('planner:scenario_list')


class ScenarioDeleteView(DeleteView):
    model = Scenario
    template_name = 'planner/scenario_confirm_delete.html'
    success_url = reverse_lazy('planner:scenario_list')


class ScenarioDetailView(DetailView):
    """Scenario detail that overlays the workflow on top of the lab layout."""

    model = Scenario
    template_name = "planner/scenario_detail.html"
    context_object_name = "scenario"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        scenario = self.object

        lab_override = self.request.GET.get("lab_id")
        lab = Lab.objects.filter(pk=lab_override).first() if lab_override else None
        if lab is None:
            try:
                lab = _resolve_lab_for_scenario(scenario)
            except Exception as exc:
                lab = None
                messages.warning(
                    self.request,
                    f"No se pudo determinar el laboratorio del escenario: {exc}",
                )
        context["lab"] = lab
        if scenario.route:
            context["route_steps"] = scenario.route.steps.select_related("technique").order_by(
                "order"
            )
        else:
            context["route_steps"] = []

        try:
            if lab is not None:
                # El diagrama usa el mismo adaptador/visualizador que el scheduler para evitar duplicar lógica.
                lab_graph = lab_from_django(lab)
                scen_def = scenario_from_django(scenario)
                context["lab_workflow_png"] = to_base64_png(
                    draw_lab_png(lab_graph, scen_def)
                )
        except Exception as exc:
            messages.warning(
                self.request,
                f"No se pudo generar el diagrama del flujo: {exc}",
            )
        context["lab_markers"] = self._build_lab_markers(scenario)
        return context

    def _build_lab_markers(self, scenario: Scenario):
        markers = []
        for lab in scenario.labs.all():
            markers.append(
                {
                    "name": lab.location_label or lab.name,
                    "lat": lab.latitude,
                    "lon": lab.longitude,
                }
            )
        return markers


# View for Allocations
def allocation_view(request, scenario_id=None):
    """Manage allocations for a scenario"""
    if scenario_id:
        scenario = get_object_or_404(Scenario, id=scenario_id)
        allocations = Allocation.objects.filter(scenario=scenario)
        computed_assignments = []
        try:
            # Validaciones explícitas antes de invocar el planificador.
            if not scenario.route:
                raise ValueError("El escenario no tiene una ruta asociada.")
            if not RouteStep.objects.filter(route=scenario.route).exists():
                raise ValueError("La ruta asociada no tiene pasos definidos.")
            if not Lab.objects.exists():
                raise ValueError("No hay laboratorios configurados.")
            # Refrescamos la sección de Assignment usando el resultado del planificador (antes se quedaba vacía).
            _, _, _, _, result = _run_fcfs_scheduler(scenario)
            computed_assignments = result.asignaciones or _serialize_schedule_events(result.eventos)
        except Exception as exc:
            messages.warning(
                request,
                f"No se pudo generar la vista de Assignment del escenario: {exc}",
            )
    else:
        scenario = None
        allocations = Allocation.objects.all()
        computed_assignments = []
    
    scenarios = Scenario.objects.all()
    
    if request.method == 'POST':
        form = AllocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Allocation saved successfully.')
            if scenario_id:
                return redirect('planner:allocation_view_scenario', scenario_id=scenario_id)
            else:
                return redirect('planner:allocation_view')
    else:
        form = AllocationForm()
        if scenario:
            form.fields['scenario'].initial = scenario
    
    context = {
        'scenario': scenario,
        'scenarios': scenarios,
        'allocations': allocations,
        'form': form,
        'computed_assignments': computed_assignments,
    }
    return render(request, 'planner/allocation_list.html', context)


class InternalRouteEditView(View):
    """Edición de la ruta interna de un laboratorio para un tipo de muestra."""

    template_name = "planner/lab_internal_route.html"

    def _get_route(self, lab: Lab, sample_type: str) -> AllocationRoute:
        route, _ = AllocationRoute.objects.get_or_create(
            lab=lab,
            sample_type=sample_type or "GENERAL",
            defaults={"name": sample_type or "General"},
        )
        return route

    def get(self, request, lab_id):
        lab = get_object_or_404(Lab, pk=lab_id)
        sample_type = request.GET.get("sample_type") or "GENERAL"
        route = self._get_route(lab, sample_type)
        route_form = AllocationRouteForm(instance=route)
        step_formset = build_allocation_step_formset(route)
        return render(
            request,
            self.template_name,
            {
                "lab": lab,
                "route": route,
                "route_form": route_form,
                "step_formset": step_formset,
                "sample_type": sample_type,
                "available_sample_types": AllocationRoute.SAMPLE_TYPES,
            },
        )

    def post(self, request, lab_id):
        lab = get_object_or_404(Lab, pk=lab_id)
        sample_type = request.POST.get("sample_type") or "GENERAL"
        route = self._get_route(lab, sample_type)
        route_form = AllocationRouteForm(request.POST, instance=route)
        step_formset = build_allocation_step_formset(route, data=request.POST)
        if route_form.is_valid() and step_formset.is_valid():
            route_form.save()
            step_formset.save()
            messages.success(request, "Ruta interna actualizada.")
            return redirect(
                reverse("planner:lab_internal_route", kwargs={"lab_id": lab.pk})
                + f"?sample_type={sample_type}"
            )
        messages.error(request, "Revisa los campos de la ruta interna.")
        return render(
            request,
            self.template_name,
            {
                "lab": lab,
                "route": route,
                "route_form": route_form,
                "step_formset": step_formset,
                "sample_type": sample_type,
                "available_sample_types": AllocationRoute.SAMPLE_TYPES,
            },
        )


# View for calculations
def calculation_view(request):
    """View to run multi-objective calculations"""
    if request.method == 'POST':
        form = CalculationForm(request.POST)
        if form.is_valid():
            scenario = form.cleaned_data['scenario']
            weight_set = form.cleaned_data['weight_set']
            synergy_cap = form.cleaned_data['synergy_cap']
            
            try:
                calculator = PIEPlannerCalculator()
                result = calculator.calculate_scenario(scenario, weight_set, synergy_cap)
                
                # Guardar resultado en la base de datos
                calc_result = CalculationResult.objects.create(
                    scenario=scenario,
                    weight_set=weight_set,
                    synergy_cap=synergy_cap,
                    **result
                )
                
                messages.success(request, 'Calculation completed successfully.')
                return redirect('planner:calculation_result', result_id=calc_result.id)
                
            except Exception as e:
                messages.error(request, f'Error during calculation: {str(e)}')
    else:
        form = CalculationForm()
    
    recent_results = CalculationResult.objects.all()[:10]
    
    context = {
        'form': form,
        'recent_results': recent_results,
    }
    return render(request, 'planner/calculation_form.html', context)


def calculation_result_view(request, result_id):
    """View to display calculation results"""
    result = get_object_or_404(CalculationResult, id=result_id)
    
    # Get detailed calculation data
    calculator = PIEPlannerCalculator()
    detailed_results = calculator.get_detailed_results(
        result.scenario, 
        result.weight_set, 
        result.synergy_cap
    )
    
    context = {
        'result': result,
        'detailed_results': detailed_results,
    }
    return render(request, 'planner/calculation_result.html', context)


# Views for data management
def data_management_view(request):
    """View for overall data management"""
    stage_definitions = StageDefinition.objects.all()
    next_order = StageDefinition.objects.aggregate(
        max_order=Max('display_order')
    )['max_order'] or 0
    stage_form = StageDefinitionForm(initial={'display_order': next_order + 1})

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_stage':
            stage_form = StageDefinitionForm(request.POST)
            if stage_form.is_valid():
                stage_form.save()
                messages.success(request, "Stage saved successfully.")
                return redirect('planner:data_management')
            else:
                messages.error(request, "Please review the stage form fields.")
        elif action == 'delete_stage':
            stage_id = request.POST.get('stage_id')
            stage = get_object_or_404(StageDefinition, pk=stage_id)
            if Technique.objects.filter(stage=stage.name).exists():
                messages.error(
                    request,
                    "You cannot delete a stage that is already assigned to techniques."
                )
            else:
                stage.delete()
                messages.success(request, "Stage deleted.")
            return redirect('planner:data_management')

    technique_stage_counts = {
        entry['stage']: entry['total']
        for entry in Technique.objects.values('stage').annotate(total=Count('stage'))
    }

    context = {
        'techniques_count': Technique.objects.count(),
        'labs_count': Lab.objects.count(),
        'scenarios_count': Scenario.objects.count(),
        'allocations_count': Allocation.objects.count(),
        'properties_count': Property.objects.count(),
        'coverages_count': Coverage.objects.count(),
        'synergies_count': Synergy.objects.count(),
        'logistics_count': Logistics.objects.count(),
        'weights_count': Weight.objects.count(),
        'stage_form': stage_form,
        'stage_rows': [
            {
                'object': stage,
                'techniques': technique_stage_counts.get(stage.name, 0),
            }
            for stage in stage_definitions
        ],
    }
    return render(request, 'planner/data_management.html', context)


# AJAX views for dynamic updates
def get_techniques_for_lab(request, lab_id):
    """Fetch available techniques for a lab"""
    lab = get_object_or_404(Lab, id=lab_id)
    lab_units = LabUnit.objects.filter(lab=lab)
    techniques = [{'id': lu.technique.id, 'name': lu.technique.name} for lu in lab_units]
    return JsonResponse({'techniques': techniques})


def get_labs_for_scenario(request, scenario_id):
    """Retrieve labs available for a scenario"""
    scenario = get_object_or_404(Scenario, id=scenario_id)
    allocations = Allocation.objects.filter(scenario=scenario)
    labs = [{'id': a.lab.id, 'name': a.lab.name} for a in allocations]
    return JsonResponse({'labs': labs})


# Vista para importar/exportar datos CSV
def import_csv_view(request):
    """View to import data from CSV"""
    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        model_type = request.POST.get('model_type')
        
        if csv_file and model_type:
            try:
                df = pd.read_csv(csv_file)
                # Implement import logic here
                messages.success(request, f'Data imported successfully for {model_type}')
            except Exception as e:
                messages.error(request, f'Error importing data: {str(e)}')
    
    context = {
        'model_choices': [
            ('technique', 'Techniques'),
            ('lab', 'Labs'),
            ('scenario', 'Scenarios'),
            ('allocation', 'Allocations'),
        ]
    }
    return render(request, 'planner/import_csv.html', context)


def export_csv_view(request):
    """View to export data to CSV"""
    model_choices = [
        ('technique', 'Techniques'),
        ('lab', 'Labs'),
        ('scenario', 'Scenarios'),
        ('allocation', 'Allocations'),
    ]

    selected_model = (
        request.POST.get('model_type')
        if request.method == 'POST'
        else request.GET.get('model_type')
    )
    export_format = (
        request.POST.get('format')
        if request.method == 'POST'
        else request.GET.get('format')
    ) or 'csv'

    if selected_model:
        try:
            data, base_filename = _build_export_payload(selected_model)
            if data is None:
                messages.error(request, f"Unknown data type '{selected_model}'.")
            elif not data:
                messages.warning(request, "There is no data to export for the selected model.")
            else:
                df = pd.DataFrame(data)
                if export_format.lower() == 'excel':
                    buffer = BytesIO()
                    df.to_excel(buffer, index=False)
                    buffer.seek(0)
                    response = HttpResponse(
                        buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    )
                    response['Content-Disposition'] = f'attachment; filename="{base_filename}.xlsx"'
                else:
                    response = HttpResponse(content_type='text/csv')
                    response['Content-Disposition'] = f'attachment; filename="{base_filename}.csv"'
                    df.to_csv(response, index=False)
                return response
        except Exception as e:
            messages.error(request, f'Error exporting {selected_model}: {str(e)}')

    context = {'model_choices': model_choices}
    return render(request, 'planner/export_csv.html', context)


# Helpers -----------------------------------------------------------------

def _build_export_payload(model_type: str):
    model_type = (model_type or "").lower()
    if model_type == 'technique':
        data = [
            {
                'tech_id': tech.tech_id,
                'name': tech.technique,
                'category': tech.category,
                'stage': tech.stage,
                'duration_hr': tech.duration_hr,
                'setup_hr': tech.setup_hr,
                'requires_hotcell': tech.hotcell,
                'default_unattended_fraction': tech.default_unattended_fraction,
                'notes': tech.notes,
            }
            for tech in Technique.objects.order_by('tech_id')
        ]
        return data, 'techniques'

    if model_type == 'lab':
        labs = Lab.objects.order_by('name')
        data = [
            {
                'name': lab.name,
                'type': lab.get_type_display(),
                'country': lab.country,
                'working_hours_per_day': lab.working_hours_per_day,
                'oee': lab.oee,
                'productive_hours_per_day': lab.productive_hours_per_day,
                'base_risk': lab.base_risk,
                'is_hotcell': lab.is_hotcell,
                'notes': lab.notes,
                'hot_cells': lab.hot_cells_count,
                'medium_hot_cells': lab.medium_hot_cells_count,
                'cold_cells': lab.cold_cells_count,
            }
            for lab in labs
        ]
        return data, 'labs'

    if model_type == 'scenario':
        scenarios = Scenario.objects.select_related('route', 'hotcell_config').order_by('name')
        data = [
            {
                'name': scenario.name,
                'route': scenario.route.name if scenario.route else '',
                'n_samples': scenario.n_samples,
                'hotcell_config': scenario.hotcell_config.name if scenario.hotcell_config else '',
                'description': scenario.description,
                'ship_days_between_stages': scenario.ship_days_between_stages,
                'base_risk': scenario.base_risk,
                'created_at': scenario.created_at.isoformat(),
            }
            for scenario in scenarios
        ]
        return data, 'scenarios'

    if model_type == 'allocation':
        allocations = Allocation.objects.select_related('scenario', 'lab', 'technique').order_by(
            'scenario__name', 'lab__name'
        )
        data = [
            {
                'scenario': alloc.scenario.name,
                'lab': alloc.lab.name,
                'technique': alloc.technique.tech_id,
                'samples': alloc.samples,
            }
            for alloc in allocations
        ]
        return data, 'allocations'

    return None, None


# ===== VISTAS PARA NUEVAS ENTIDADES =====

# Vistas para Hot Cells
class HotCellListView(ListView):
    model = HotCell
    template_name = 'planner/hotcell_list.html'
    context_object_name = 'hotcells'
    paginate_by = 20


class HotCellCreateView(CreateView):
    model = HotCell
    form_class = HotCellForm
    template_name = 'planner/hotcell_form.html'
    success_url = reverse_lazy('planner:hotcell_list')


class HotCellUpdateView(UpdateView):
    model = HotCell
    form_class = HotCellForm
    template_name = 'planner/hotcell_form.html'
    success_url = reverse_lazy('planner:hotcell_list')


class HotCellDeleteView(DeleteView):
    model = HotCell
    template_name = 'planner/hotcell_confirm_delete.html'
    success_url = reverse_lazy('planner:hotcell_list')


# Vistas para Celdas
class CellListView(ListView):
    model = Cell
    template_name = 'planner/cell_list.html'
    context_object_name = 'cells'
    paginate_by = 20


class CellCreateView(CreateView):
    model = Cell
    form_class = CellForm
    template_name = 'planner/cell_form.html'
    success_url = reverse_lazy('planner:cell_list')


class CellUpdateView(UpdateView):
    model = Cell
    form_class = CellForm
    template_name = 'planner/cell_form.html'
    success_url = reverse_lazy('planner:cell_list')


class CellDeleteView(DeleteView):
    model = Cell
    template_name = 'planner/cell_confirm_delete.html'
    success_url = reverse_lazy('planner:cell_list')


# Vistas para Recursos
class ResourceListView(ListView):
    model = Resource
    template_name = 'planner/resource_list.html'
    context_object_name = 'resources'
    paginate_by = 20


class ResourceCreateView(CreateView):
    model = Resource
    form_class = ResourceForm
    template_name = 'planner/resource_form.html'
    success_url = reverse_lazy('planner:resource_list')


class ResourceUpdateView(UpdateView):
    model = Resource
    form_class = ResourceForm
    template_name = 'planner/resource_form.html'
    success_url = reverse_lazy('planner:resource_list')


class ResourceDeleteView(DeleteView):
    model = Resource
    template_name = 'planner/resource_confirm_delete.html'
    success_url = reverse_lazy('planner:resource_list')


# Vistas para Planes de Proceso
class ProcessPlanListView(ListView):
    model = ProcessPlan
    template_name = 'planner/processplan_list.html'
    context_object_name = 'processplans'
    paginate_by = 20


class ProcessPlanCreateView(CreateView):
    model = ProcessPlan
    form_class = ProcessPlanForm
    template_name = 'planner/processplan_form.html'
    success_url = reverse_lazy('planner:processplan_list')


class ProcessPlanUpdateView(UpdateView):
    model = ProcessPlan
    form_class = ProcessPlanForm
    template_name = 'planner/processplan_form.html'
    success_url = reverse_lazy('planner:processplan_list')


class ProcessPlanDeleteView(DeleteView):
    model = ProcessPlan
    template_name = 'planner/processplan_confirm_delete.html'
    success_url = reverse_lazy('planner:processplan_list')


# Vistas para Pasos de Proceso
class ProcessStepListView(ListView):
    model = ProcessStep
    template_name = 'planner/processstep_list.html'
    context_object_name = 'processsteps'
    paginate_by = 20


class ProcessStepCreateView(CreateView):
    model = ProcessStep
    form_class = ProcessStepForm
    template_name = 'planner/processstep_form.html'
    success_url = reverse_lazy('planner:processstep_list')


class ProcessStepUpdateView(UpdateView):
    model = ProcessStep
    form_class = ProcessStepForm
    template_name = 'planner/processstep_form.html'
    success_url = reverse_lazy('planner:processstep_list')


class ProcessStepDeleteView(DeleteView):
    model = ProcessStep
    template_name = 'planner/processstep_confirm_delete.html'
    success_url = reverse_lazy('planner:processstep_list')


# Views for sample batches
class SampleBatchListView(ListView):
    model = SampleBatch
    template_name = 'planner/samplebatch_list.html'
    context_object_name = 'samplebatches'
    paginate_by = 20


class SampleBatchCreateView(CreateView):
    model = SampleBatch
    form_class = SampleBatchForm
    template_name = 'planner/samplebatch_form.html'
    success_url = reverse_lazy('planner:samplebatch_list')


class SampleBatchUpdateView(UpdateView):
    model = SampleBatch
    form_class = SampleBatchForm
    template_name = 'planner/samplebatch_form.html'
    success_url = reverse_lazy('planner:samplebatch_list')


class SampleBatchDeleteView(DeleteView):
    model = SampleBatch
    template_name = 'planner/samplebatch_confirm_delete.html'
    success_url = reverse_lazy('planner:samplebatch_list')


# View for optimized scheduling
def scheduling_view(request):
    """View for optimized scheduling"""
    if request.method == 'POST':
        form = SchedulingForm(request.POST)
        if form.is_valid():
            scenario = form.cleaned_data['scenario']
            weight_set = form.cleaned_data['weight_set']
            sample_batches = form.cleaned_data['sample_batches']
            optimization_mode = form.cleaned_data['optimization_mode']
            time_limit = form.cleaned_data['time_limit']
            
            try:
                scheduler = PIEScheduler()
                result = scheduler.create_scheduling_result(
                    scenario, weight_set, sample_batches, optimization_mode
                )
                
                messages.success(request, 'Scheduling completed successfully.')
                return redirect('planner:scheduling_result', result_id=result.id)
                
            except Exception as e:
                messages.error(request, f'Error during scheduling: {str(e)}')
    else:
        form = SchedulingForm()
    
    recent_results = SchedulingResult.objects.all()[:10]
    
    context = {
        'form': form,
        'recent_results': recent_results,
    }
    return render(request, 'planner/scheduling_form.html', context)


def scheduling_result_view(request, result_id):
    """View to display scheduling results"""
    result = get_object_or_404(SchedulingResult, id=result_id)
    
    # Get detailed analysis
    gantt_data = SchedulingAnalyzer.get_gantt_data(result)
    utilization = SchedulingAnalyzer.get_utilization_analysis(result)
    bottlenecks = SchedulingAnalyzer.get_bottleneck_analysis(result)
    
    context = {
        'result': result,
        'gantt_data': gantt_data,
        'utilization': utilization,
        'bottlenecks': bottlenecks,
    }
    return render(request, 'planner/scheduling_result.html', context)


def _resolve_lab_for_scenario(scenario: Scenario) -> Lab:
    lab_attr = getattr(scenario, "lab", None)
    if lab_attr:
        return lab_attr
    allocation = (
        Allocation.objects.filter(scenario=scenario).select_related("lab").first()
    )
    if allocation:
        return allocation.lab
    lab = Lab.objects.first()
    if lab is None:
        raise ValueError("No hay laboratorios configurados en el sistema.")
    return lab


def _run_fcfs_scheduler(scenario: Scenario):
    workflow = getattr(scenario, "route", None)
    if workflow is None:
        raise ValueError("El escenario seleccionado no tiene una ruta asociada.")
    lab = _resolve_lab_for_scenario(scenario)
    lab_graph = lab_from_django(lab)
    scen_def = scenario_from_django(scenario, workflow)
    durations = durations_from_catalog()
    result = planificar_fcfs(lab_graph, scen_def, durations, t_transfer=0.0)
    return lab, lab_graph, scen_def, durations, result


def _build_utilization_rows(result):
    filas = []
    makespan = result.makespan_h or 0.0
    for instancia, horas in sorted(result.uso_por_instancia.items()):
        porcentaje = (horas / makespan * 100.0) if makespan > 0 else 0.0
        filas.append(
            {
                "instancia": instancia,
                "horas": horas,
                "porcentaje": porcentaje,
            }
        )
    return filas


def _build_schedule_csv(result):
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["muestra", "tipo", "paso", "instancia", "inicio_h", "fin_h", "espera_h", "proceso_h"]
    )
    for evento in result.eventos:
        writer.writerow(
            [
                evento.muestra,
                evento.tipo,
                evento.paso,
                evento.instancia,
                f"{evento.inicio_h:.3f}",
                f"{evento.fin_h:.3f}",
                f"{evento.espera_h:.3f}",
                f"{evento.proceso_h:.3f}",
            ]
        )
    return buffer.getvalue()


def _serialize_schedule_events(events: List[ScheduleEvent]):
    return [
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
        for event in events
    ]


def _interactive_config(lab, scenario, scen_def, durations, result, csv_url):
    default_lots = [
        {"type": tipo, "quantity": scen_def.lotes.get(tipo, 0)}
        for tipo in scen_def.lotes.keys()
    ]
    default_routes = [
        {"type": tipo, "steps": ruta.pasos} for tipo, ruta in scen_def.rutas.items()
    ]
    return {
        "labId": lab.pk,
        "labGraphUrl": reverse('planner:api_lab_graph', args=[lab.pk]),
        "scheduleApiUrl": reverse('planner:api_schedule_fcfs'),
        "scenarioName": scenario.name,
        "defaultLots": default_lots,
        "defaultRoutes": default_routes,
        "defaultDurations": durations,
        "tTransfer": 0.0,
        "initialEvents": _serialize_schedule_events(result.eventos),
        "initialMakespan": result.makespan_h,
        "initialUtilization": result.uso_por_instancia,
        "csvUrl": csv_url,
    }


def scheduling_fcfs_view(request, scenario_id):
    scenario = get_object_or_404(Scenario, pk=scenario_id)
    try:
        lab, lab_graph, scen_def, durations, result = _run_fcfs_scheduler(scenario)
    except Exception as exc:
        messages.error(request, f"No fue posible planificar el escenario: {exc}")
        return redirect('planner:scheduling')

    lab_png = to_base64_png(draw_lab_png(lab_graph, scen_def))
    gantt_png = to_base64_png(draw_gantt_png(result.eventos))
    interactive_cfg = _interactive_config(
        lab,
        scenario,
        scen_def,
        durations,
        result,
        csv_url=reverse('planner:scheduling_fcfs_csv', args=[scenario.pk]),
    )

    context = {
        "scenario": scenario,
        "lab_png_b64": lab_png,
        "gantt_png_b64": gantt_png,
        "makespan_h": result.makespan_h,
        "util_por_celda": _build_utilization_rows(result),
        "fcfs_events": result.eventos,
        "fcfs_csv_url": interactive_cfg["csvUrl"],
        "lab_seleccionado": lab,
        "interactive_config_json": json.dumps(interactive_cfg, ensure_ascii=False),
    }
    return render(request, 'planner/scheduling_result.html', context)


def scheduling_fcfs_csv(request, scenario_id):
    scenario = get_object_or_404(Scenario, pk=scenario_id)
    try:
        _, _, _, _, result = _run_fcfs_scheduler(scenario)
    except Exception as exc:
        messages.error(request, f"No fue posible generar el CSV: {exc}")
        return redirect('planner:scheduling_fcfs', scenario_id=scenario_id)

    csv_data = _build_schedule_csv(result)
    response = HttpResponse(csv_data, content_type="text/csv")
    filename = f"fcfs_schedule_{scenario.pk}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# Vista para Constructor de Hot Cell
def hotcell_builder_view(request, hotcell_id=None):
    """Hierarchical Hot Cell builder"""
    if hotcell_id:
        hotcell = get_object_or_404(HotCell, id=hotcell_id)
        cells = Cell.objects.filter(hotcell=hotcell)
    else:
        hotcell = None
        cells = Cell.objects.none()
    
    hotcells = HotCell.objects.filter(is_active=True)
    
    context = {
        'hotcell': hotcell,
        'hotcells': hotcells,
        'cells': cells,
    }
    return render(request, 'planner/hotcell_builder.html', context)


# View for route designer
def process_plan_designer_view(request, plan_id=None):
    """Process route designer"""
    if plan_id:
        plan = get_object_or_404(ProcessPlan, id=plan_id)
        steps = ProcessStep.objects.filter(plan=plan).order_by('order')
    else:
        plan = None
        steps = ProcessStep.objects.none()
    
    plans = ProcessPlan.objects.filter(is_active=True)
    
    context = {
        'plan': plan,
        'plans': plans,
        'steps': steps,
    }
    return render(request, 'planner/process_plan_designer.html', context)


# Vista para Calendario de Secuencias
def scheduling_calendar_view(request):
    """Calendario de secuencias y Gantt"""
    results = SchedulingResult.objects.all()[:10]
    
    context = {
        'results': results,
    }
    return render(request, 'planner/scheduling_calendar.html', context)


# ===== Views for the time engine =====

class TimeRouteListView(ListView):
    """List time routes"""
    model = TimeRoute
    template_name = 'planner/time_route_list.html'
    context_object_name = 'routes'
    paginate_by = 20


class TimeRouteCreateView(CreateView):
    """Create new time route"""
    model = TimeRoute
    form_class = TimeRouteForm
    template_name = 'planner/time_route_form.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteUpdateView(UpdateView):
    """Edit time route"""
    model = TimeRoute
    form_class = TimeRouteForm
    template_name = 'planner/time_route_form.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteDeleteView(DeleteView):
    """Delete time route"""
    model = TimeRoute
    template_name = 'planner/time_route_confirm_delete.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteBuilderView(CreateView):
    """Analysis route builder"""
    template_name = 'planner/time_route_builder.html'
    form_class = TimeRouteBuilderForm
    success_url = reverse_lazy('planner:time_route_list')
    
    def form_valid(self, form):
        # Create the route
        route = TimeRoute.objects.create(
            name=form.cleaned_data['route_name'],
            description=form.cleaned_data['route_description']
        )
        
        # Add steps based on selections preserving stage ordering
        order = 1
        from .time_engine import get_default_batch_sizes, get_default_unattended_fractions
        
        selected_ids = []
        for field_name in TimeRouteBuilderForm.STAGE_ALIASES.keys():
            selected_ids.extend(form.cleaned_data.get(field_name, []))
        
        # Normalize ids (form returns strings)
        normalized_ids = [int(pk) for pk in selected_ids if pk]
        techniques_map = Technique.objects.in_bulk(normalized_ids)
        batch_defaults = get_default_batch_sizes()
        unattended_defaults = get_default_unattended_fractions()
        
        for field_name in TimeRouteBuilderForm.STAGE_ALIASES.keys():
            for tech_pk in form.cleaned_data.get(field_name, []):
                tech = techniques_map.get(int(tech_pk))
                if not tech:
                    continue
                TimeRouteStep.objects.create(
                    route=route,
                    technique=tech,
                    order=order,
                    default_batch_size=batch_defaults.get(tech.tech_id, 1),
                    default_unattended_fraction=unattended_defaults.get(tech.tech_id, 0.0)
                )
                order += 1
        
        messages.success(self.request, f'Ruta "{route.name}" creada exitosamente.')
        return redirect('planner:time_route_detail', pk=route.pk)


class TimeRouteDetailView(DetailView):
    """Time route detail"""
    model = TimeRoute
    template_name = 'planner/time_route_detail.html'
    context_object_name = 'route'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['steps'] = self.object.timeroutestep_set.all().order_by('order')
        context['calculations'] = self.object.timecalculation_set.all().order_by('-created_at')[:5]
        return context


class TimeCalculationView(CreateView):
    """Main time calculation view"""
    template_name = 'planner/time_calculation.html'
    form_class = TimeCalculationParametersForm
    
    def dispatch(self, request, *args, **kwargs):
        self._selected_route = None
        return super().dispatch(request, *args, **kwargs)
    
    def _get_selected_route(self):
        if self._selected_route is not None:
            return self._selected_route
        route_id = self.request.POST.get('route_id') or self.request.GET.get('route_id')
        route = None
        if route_id:
            route = TimeRoute.objects.filter(pk=route_id).first()
        self._selected_route = route
        return route
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['route'] = self._get_selected_route()
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['routes'] = TimeRoute.objects.filter(is_active=True)
        context['recent_calculations'] = TimeCalculation.objects.all().order_by('-created_at')[:10]
        selected_route = self._get_selected_route()
        context['selected_route'] = selected_route
        if selected_route:
            context['route_steps'] = selected_route.timeroutestep_set.all().order_by('order')
        else:
            context['route_steps'] = []
        
        form = context.get('form')
        dynamic_fields = []
        if form and hasattr(form, 'dynamic_step_fields'):
            for meta in form.dynamic_step_fields:
                dynamic_fields.append({
                    'step': meta['step'],
                    'batch_field': form[meta['batch_field']],
                    'unattended_field': form[meta['unattended_field']],
                })
        context['step_parameters'] = dynamic_fields
        return context
    
    def form_valid(self, form):
        # Retrieve the selected route
        route = self._get_selected_route()
        if not route:
            messages.error(self.request, 'You must select a route.')
            return self.form_invalid(form)
        
        # Build engine parameters
        from .time_engine import RunParams, compute_route_times, kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed
        
        # Get route technique sequence
        route_steps = list(route.timeroutestep_set.all().select_related('technique').order_by('order'))
        
        if not route_steps:
            messages.error(self.request, 'The selected route has no defined steps.')
            return self.form_invalid(form)
        
        # Build batch and unattended parameters
        batch_sizes = {}
        unattended_fractions = {}
        for step in route_steps:
            tech_code = step.technique.tech_id
            batch_field = f"batch_size_{step.pk}"
            unattended_field = f"unattended_{step.pk}"
            batch_value = form.cleaned_data.get(batch_field)
            if batch_value is None:
                batch_value = step.default_batch_size or 1
            unattended_value = form.cleaned_data.get(unattended_field)
            if unattended_value is None:
                unattended_value = (
                    step.default_unattended_fraction
                    if step.default_unattended_fraction is not None
                    else step.technique.default_unattended_fraction or 0.0
                )
            batch_sizes[tech_code] = batch_value
            unattended_fractions[tech_code] = unattended_value
        
        # Create execution parameters
        params = RunParams(
            n_samples=form.cleaned_data['n_samples'],
            batch_size=batch_sizes,
            unattended_frac=unattended_fractions
        )
        
        # Run calculation
        try:
            results = compute_route_times(route_steps, params)
            
            # Calcular KPIs
            hotcell_fraction = kpi_hotcell_fraction(results)
            operator_fraction = kpi_operator_fraction(results)
            available_hours = form.cleaned_data['available_hours_per_cell']
            cells_needed = estimate_cells_needed(results, available_hours)
            
            # Guardar resultado en BD
            calculation = TimeCalculation.objects.create(
                route=route,
                n_samples=params.n_samples,
                batch_sizes=batch_sizes,
                unattended_fractions=unattended_fractions,
                total_calendar_hours=results.total_calendar_hr,
                total_hotcell_hours=results.total_hotcell_hr,
                total_operator_hours=results.total_operator_hr,
                hotcell_fraction=hotcell_fraction,
                operator_fraction=operator_fraction,
                estimated_cells_needed=cells_needed,
                calculation_notes=form.cleaned_data['calculation_notes']
            )
            
            # Save details per technique
            for task_result in results.per_task:
                TimeCalculationDetail.objects.create(
                    calculation=calculation,
                    technique_id=task_result.tech_id,
                    technique_name=task_result.technique_name,
                    n_batches=task_result.n_batches,
                    calendar_hours=task_result.calendar_hr,
                    hotcell_hours=task_result.hotcell_hr,
                    operator_hours=task_result.operator_hr,
                    batch_size=batch_sizes.get(task_result.tech_id, 1),
                    unattended_fraction=unattended_fractions.get(task_result.tech_id, 0.0)
                )
            
            messages.success(self.request, 'Time calculation completed successfully.')
            return redirect('planner:time_calculation_result', pk=calculation.pk)
            
        except Exception as e:
            messages.error(self.request, f'Error during calculation: {str(e)}')
            return self.form_invalid(form)


class TimeCalculationResultView(DetailView):
    """Time calculation result"""
    model = TimeCalculation
    template_name = 'planner/time_calculation_result.html'
    context_object_name = 'calculation'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['details'] = self.object.timecalculationdetail_set.all().order_by('technique_id')
        
        # Add route information
        context['route_steps'] = self.object.route.timeroutestep_set.all().order_by('order')
        
        # Calculate additional statistics
        total_hours = self.object.total_calendar_hours
        context['hotcell_percentage'] = (self.object.total_hotcell_hours / total_hours * 100) if total_hours > 0 else 0
        context['operator_percentage'] = (self.object.total_operator_hours / total_hours * 100) if total_hours > 0 else 0

        from .time_engine import RunParams, compute_route_times

        route_steps = list(self.object.route.timeroutestep_set.all().select_related('technique').order_by('order'))
        params = RunParams(
            n_samples=self.object.n_samples,
            batch_size=self.object.batch_sizes,
            unattended_frac=self.object.unattended_fractions,
        )
        recomputed = compute_route_times(route_steps, params)
        cell_rows = []
        for stat in recomputed.cell_utilization.values():
            machines = stat.get('machines', 1) or 1
            slots = stat.get('concurrent_slots', 1) or 1
            phpd = stat.get('phpd', 24) or 24
            capacity_per_day = machines * slots * phpd
            utilization_days = (
                stat.get('calendar_hr', 0.0) / capacity_per_day if capacity_per_day else 0.0
            )
            row = {
                **stat,
                'capacity_per_day': capacity_per_day,
                'utilization_days': utilization_days,
            }
            cell_rows.append(row)
        context['cell_stats'] = cell_rows
        
        return context


class TimeCalculationListView(ListView):
    """Time calculation list"""
    model = TimeCalculation
    template_name = 'planner/time_calculation_list.html'
    context_object_name = 'calculations'
    paginate_by = 20
    ordering = ['-created_at']


def time_calculation_export(request, pk):
    """Export time calculation result to CSV"""
    calculation = get_object_or_404(TimeCalculation, pk=pk)
    details = calculation.timecalculationdetail_set.all()
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="time_calculation_{calculation.pk}.csv"'
    
    import csv
    writer = csv.writer(response)
    
    # Encabezados
    writer.writerow(['Technique', 'Name', 'Batches', 'Calendar Hours', 'Hot Cell Hours', 'Operator Hours', 'Batch Size', 'Unattended Fraction'])
    
    # Datos
    for detail in details:
        writer.writerow([
            detail.technique_id,
            detail.technique_name,
            detail.n_batches,
            f"{detail.calendar_hours:.2f}",
            f"{detail.hotcell_hours:.2f}",
            f"{detail.operator_hours:.2f}",
            detail.batch_size,
            f"{detail.unattended_fraction:.2f}"
        ])
    
    # Totales
    writer.writerow([])
    writer.writerow(['TOTALES', '', '', 
                     f"{calculation.total_calendar_hours:.2f}",
                     f"{calculation.total_hotcell_hours:.2f}",
                     f"{calculation.total_operator_hours:.2f}",
                     '', ''])
    
    return response


# ===== NUEVAS VISTAS PARA EXCEL =====

from .excel_utils import export_techniques_to_excel, import_techniques_from_excel, create_excel_response
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import json


def technique_export_excel(request):
    """Export all techniques to Excel"""
    try:
        excel_data = export_techniques_to_excel()
        return create_excel_response(excel_data, 'techniques_pie_planner.xlsx')
    except Exception as e:
        messages.error(request, f"Error exporting: {str(e)}")
        return redirect('planner:technique_list')


def technique_import_excel(request):
    """Import techniques from an Excel file"""
    if request.method == 'POST':
        if 'excel_file' not in request.FILES:
            messages.error(request, "No file was selected")
            return redirect('planner:technique_list')
        
        excel_file = request.FILES['excel_file']
        
        # Validate extension
        if not excel_file.name.endswith(('.xlsx', '.xls')):
            messages.error(request, "The file must be an Excel document (.xlsx or .xls)")
            return redirect('planner:technique_list')
        
        try:
            result = import_techniques_from_excel(excel_file)
            
            if result['success']:
                messages.success(
                    request, 
                    f"Import successful: {result['created']} techniques created, {result['updated']} updated"
                )
                
                if result['errors']:
                    error_msg = "Errors found:\n" + "\n".join(result['errors'][:5])
                    if len(result['errors']) > 5:
                        error_msg += f"\n... and {len(result['errors']) - 5} additional errors"
                    messages.warning(request, error_msg)
            else:
                messages.error(request, f"Import error: {result['error']}")
                
        except Exception as e:
            messages.error(request, f"Error processing the file: {str(e)}")
    
    return redirect('planner:technique_list')


def technique_bulk_edit(request):
    """Excel-like bulk edit view"""
    if request.method == 'POST':
        try:
            # Procesar datos enviados desde la interfaz tipo Excel
            data = json.loads(request.body)
            techniques_data = data.get('techniques', [])
            
            created_count = 0
            updated_count = 0
            errors = []
            
            for tech_data in techniques_data:
                try:
                    tech_id = tech_data.get('tech_id', '').strip()
                    if not tech_id:
                        continue
                    
                    # Create or update technique
                    technique, created = Technique.objects.get_or_create(
                        tech_id=tech_id,
                        defaults={
                            'technique': tech_data.get('technique', '').strip(),
                            'category': tech_data.get('category', 'Initial').strip(),
                            'stage': tech_data.get('stage', '1. Manejo inicial').strip(),
                            'duration_hr': float(tech_data.get('duration_hr', 1.0)),
                            'setup_hr': float(tech_data.get('setup_hr', 0.0)),
                            'hotcell': bool(tech_data.get('hotcell', False)),
                            'notes': tech_data.get('notes', '').strip()
                        }
                    )
                    
                    if created:
                        created_count += 1
                    else:
                        # Update existing technique
                        technique.technique = tech_data.get('technique', '').strip()
                        technique.category = tech_data.get('category', technique.category).strip()
                        technique.stage = tech_data.get('stage', technique.stage).strip()
                        technique.duration_hr = float(tech_data.get('duration_hr', technique.duration_hr))
                        technique.setup_hr = float(tech_data.get('setup_hr', technique.setup_hr))
                        technique.hotcell = bool(tech_data.get('hotcell', technique.hotcell))
                        technique.notes = tech_data.get('notes', technique.notes).strip()
                        technique.save()
                        updated_count += 1
                        
                except Exception as e:
                    errors.append(f"Error in technique {tech_data.get('tech_id', 'N/A')}: {str(e)}")
            
            return JsonResponse({
                'success': True,
                'created': created_count,
                'updated': updated_count,
                'errors': errors
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    # GET: display bulk-edit interface
    techniques = Technique.objects.all().order_by('stage', 'tech_id')
    
    # Preparar datos para la interfaz tipo Excel
    techniques_data = []
    for tech in techniques:
        techniques_data.append({
            'id': tech.id,
            'tech_id': tech.tech_id,
            'technique': tech.technique,
            'category': tech.category,
            'stage': tech.stage,
            'duration_hr': tech.duration_hr,
            'setup_hr': tech.setup_hr,
            'hotcell': tech.hotcell,
            'notes': tech.notes
        })
    
    # Fetch distinct values for autocomplete
    categories = Technique.objects.values_list('category', flat=True).distinct().order_by('category')
    stages = Technique.objects.values_list('stage', flat=True).distinct().order_by('stage')
    
    context = {
        'techniques': techniques_data,
        'categories': list(categories),
        'stages': list(stages),
        'total_techniques': len(techniques_data)
    }
    
    return render(request, 'planner/technique_bulk_edit.html', context)


def technique_bulk_edit_data(request):
    """API to retrieve technique data for bulk editing"""
    techniques = Technique.objects.all().order_by('stage', 'tech_id')
    
    data = []
    for tech in techniques:
        data.append({
            'id': tech.id,
            'tech_id': tech.tech_id,
            'technique': tech.technique,
            'category': tech.category,
            'stage': tech.stage,
            'duration_hr': tech.duration_hr,
            'setup_hr': tech.setup_hr,
            'hotcell': tech.hotcell,
            'notes': tech.notes
        })
    
    return JsonResponse({
        'techniques': data,
        'categories': list(Technique.objects.values_list('category', flat=True).distinct()),
        'stages': list(Technique.objects.values_list('stage', flat=True).distinct())
    })
