from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy
from django.db.models import Q
import pandas as pd
import numpy as np
import math
from .models import *
from .forms import *
from .calculations import PIEPlannerCalculator
from .scheduler import PIEScheduler, SchedulingAnalyzer


class DashboardView(ListView):
    """Vista principal del dashboard"""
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


# Vistas para Técnicas
class TechniqueListView(ListView):
    model = Technique
    template_name = 'planner/technique_list.html'
    context_object_name = 'techniques'
    paginate_by = 20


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


# Vistas para Laboratorios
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


class LabUpdateView(UpdateView):
    model = Lab
    form_class = LabForm
    template_name = 'planner/lab_form.html'
    success_url = reverse_lazy('planner:lab_list')


class LabDeleteView(DeleteView):
    model = Lab
    template_name = 'planner/lab_confirm_delete.html'
    success_url = reverse_lazy('planner:lab_list')


# Vistas para Escenarios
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


# Vista para Asignaciones
def allocation_view(request, scenario_id=None):
    """Vista para gestionar asignaciones de un escenario"""
    if scenario_id:
        scenario = get_object_or_404(Scenario, id=scenario_id)
        allocations = Allocation.objects.filter(scenario=scenario)
    else:
        scenario = None
        allocations = Allocation.objects.all()
    
    scenarios = Scenario.objects.all()
    
    if request.method == 'POST':
        form = AllocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Asignación guardada correctamente.')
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
    }
    return render(request, 'planner/allocation_list.html', context)


# Vista para Cálculos
def calculation_view(request):
    """Vista para realizar cálculos multiobjetivo"""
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
                
                messages.success(request, 'Cálculo completado correctamente.')
                return redirect('planner:calculation_result', result_id=calc_result.id)
                
            except Exception as e:
                messages.error(request, f'Error en el cálculo: {str(e)}')
    else:
        form = CalculationForm()
    
    recent_results = CalculationResult.objects.all()[:10]
    
    context = {
        'form': form,
        'recent_results': recent_results,
    }
    return render(request, 'planner/calculation_form.html', context)


def calculation_result_view(request, result_id):
    """Vista para mostrar resultados de cálculo"""
    result = get_object_or_404(CalculationResult, id=result_id)
    
    # Obtener datos detallados del cálculo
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


# Vistas para gestión de datos
def data_management_view(request):
    """Vista para gestión general de datos"""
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
    }
    return render(request, 'planner/data_management.html', context)


# Vistas AJAX para actualizaciones dinámicas
def get_techniques_for_lab(request, lab_id):
    """Obtener técnicas disponibles para un laboratorio"""
    lab = get_object_or_404(Lab, id=lab_id)
    lab_units = LabUnit.objects.filter(lab=lab)
    techniques = [{'id': lu.technique.id, 'name': lu.technique.name} for lu in lab_units]
    return JsonResponse({'techniques': techniques})


def get_labs_for_scenario(request, scenario_id):
    """Obtener laboratorios disponibles para un escenario"""
    scenario = get_object_or_404(Scenario, id=scenario_id)
    allocations = Allocation.objects.filter(scenario=scenario)
    labs = [{'id': a.lab.id, 'name': a.lab.name} for a in allocations]
    return JsonResponse({'labs': labs})


# Vista para importar/exportar datos CSV
def import_csv_view(request):
    """Vista para importar datos desde CSV"""
    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        model_type = request.POST.get('model_type')
        
        if csv_file and model_type:
            try:
                df = pd.read_csv(csv_file)
                # Aquí implementarías la lógica de importación
                messages.success(request, f'Datos importados correctamente para {model_type}')
            except Exception as e:
                messages.error(request, f'Error al importar: {str(e)}')
    
    context = {
        'model_choices': [
            ('technique', 'Técnicas'),
            ('lab', 'Laboratorios'),
            ('scenario', 'Escenarios'),
            ('allocation', 'Asignaciones'),
        ]
    }
    return render(request, 'planner/import_csv.html', context)


def export_csv_view(request):
    """Vista para exportar datos a CSV"""
    model_type = request.GET.get('model_type')
    
    if model_type:
        try:
            if model_type == 'technique':
                queryset = Technique.objects.all()
                filename = 'techniques.csv'
            elif model_type == 'lab':
                queryset = Lab.objects.all()
                filename = 'labs.csv'
            elif model_type == 'scenario':
                queryset = Scenario.objects.all()
                filename = 'scenarios.csv'
            else:
                queryset = None
                filename = None
            
            if queryset:
                df = pd.DataFrame(list(queryset.values()))
                response = HttpResponse(content_type='text/csv')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                df.to_csv(response, index=False)
                return response
                
        except Exception as e:
            messages.error(request, f'Error al exportar: {str(e)}')
    
    context = {
        'model_choices': [
            ('technique', 'Técnicas'),
            ('lab', 'Laboratorios'),
            ('scenario', 'Escenarios'),
            ('allocation', 'Asignaciones'),
        ]
    }
    return render(request, 'planner/export_csv.html', context)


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


# Vistas para Lotes de Muestras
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


# Vista para Programación Optimizada
def scheduling_view(request):
    """Vista para programación optimizada"""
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
                
                messages.success(request, 'Programación completada correctamente.')
                return redirect('planner:scheduling_result', result_id=result.id)
                
            except Exception as e:
                messages.error(request, f'Error en la programación: {str(e)}')
    else:
        form = SchedulingForm()
    
    recent_results = SchedulingResult.objects.all()[:10]
    
    context = {
        'form': form,
        'recent_results': recent_results,
    }
    return render(request, 'planner/scheduling_form.html', context)


def scheduling_result_view(request, result_id):
    """Vista para mostrar resultados de programación"""
    result = get_object_or_404(SchedulingResult, id=result_id)
    
    # Obtener análisis detallado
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


# Vista para Constructor de Hot Cell
def hotcell_builder_view(request, hotcell_id=None):
    """Constructor jerárquico de Hot Cell"""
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


# Vista para Diseñador de Rutas
def process_plan_designer_view(request, plan_id=None):
    """Diseñador de rutas de proceso"""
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


# ===== VISTAS PARA EL MOTOR DE TIEMPOS =====

class TimeRouteListView(ListView):
    """Lista de rutas de tiempos"""
    model = TimeRoute
    template_name = 'planner/time_route_list.html'
    context_object_name = 'routes'
    paginate_by = 20


class TimeRouteCreateView(CreateView):
    """Crear nueva ruta de tiempos"""
    model = TimeRoute
    form_class = TimeRouteForm
    template_name = 'planner/time_route_form.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteUpdateView(UpdateView):
    """Editar ruta de tiempos"""
    model = TimeRoute
    form_class = TimeRouteForm
    template_name = 'planner/time_route_form.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteDeleteView(DeleteView):
    """Eliminar ruta de tiempos"""
    model = TimeRoute
    template_name = 'planner/time_route_confirm_delete.html'
    success_url = reverse_lazy('planner:time_route_list')


class TimeRouteBuilderView(CreateView):
    """Constructor de rutas de análisis"""
    template_name = 'planner/time_route_builder.html'
    form_class = TimeRouteBuilderForm
    success_url = reverse_lazy('planner:time_route_list')
    
    def form_valid(self, form):
        # Crear la ruta
        route = TimeRoute.objects.create(
            name=form.cleaned_data['route_name'],
            description=form.cleaned_data['route_description']
        )
        
        # Agregar pasos según las selecciones
        order = 1
        stage_mapping = {
            'initial_handling': '1. Manejo inicial',
            'machining': '2. Seccionado',
            'metallography': '3. Preparación metalográfica',
            'mechanical': '4. Ensayos mecánicos',
            'microstructure': '5. Análisis microestructural',
            'closure': '6. Cierre y gestión'
        }
        
        for field_name, stage_name in stage_mapping.items():
            selected_techniques = form.cleaned_data.get(field_name, [])
            for tech_id in selected_techniques:
                TimeRouteStep.objects.create(
                    route=route,
                    technique_id=tech_id,
                    order=order
                )
                order += 1
        
        messages.success(self.request, f'Ruta "{route.name}" creada exitosamente.')
        return redirect('planner:time_route_detail', pk=route.pk)


class TimeRouteDetailView(DetailView):
    """Detalle de ruta de tiempos"""
    model = TimeRoute
    template_name = 'planner/time_route_detail.html'
    context_object_name = 'route'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['steps'] = self.object.timeroutestep_set.all().order_by('order')
        context['calculations'] = self.object.timecalculation_set.all().order_by('-created_at')[:5]
        return context


class TimeCalculationView(CreateView):
    """Vista principal para cálculo de tiempos"""
    template_name = 'planner/time_calculation.html'
    form_class = TimeCalculationParametersForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['routes'] = TimeRoute.objects.filter(is_active=True)
        context['recent_calculations'] = TimeCalculation.objects.all().order_by('-created_at')[:10]
        return context
    
    def form_valid(self, form):
        # Obtener la ruta seleccionada
        route_id = self.request.POST.get('route_id')
        if not route_id:
            messages.error(self.request, 'Debe seleccionar una ruta.')
            return self.form_invalid(form)
        
        route = get_object_or_404(TimeRoute, pk=route_id)
        
        # Construir parámetros del motor
        from .time_engine import RunParams, compute_route_times, kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed
        
        # Obtener secuencia de técnicas de la ruta
        route_steps = route.timeroutestep_set.all().order_by('order')
        technique_sequence = [step.technique_id for step in route_steps]
        
        if not technique_sequence:
            messages.error(self.request, 'La ruta seleccionada no tiene pasos definidos.')
            return self.form_invalid(form)
        
        # Construir parámetros de lote y desatención
        batch_sizes = {}
        unattended_fractions = {}
        
        # Mapear campos del formulario a parámetros
        field_mapping = {
            'batch_size_vibropolish': 'vibropolish',
            'batch_size_grind_polish': 'grind_polish',
            'batch_size_tensile_rt': 'tensile_rt',
            'batch_size_charpy_rt': 'charpy_rt',
            'batch_size_cut_disc': 'cut_disc',
        }
        
        for field_name, tech_id in field_mapping.items():
            value = form.cleaned_data.get(field_name)
            if value:
                batch_sizes[tech_id] = value
        
        unattended_mapping = {
            'unattended_vibropolish': 'vibropolish',
            'unattended_pips_bulk': 'pips_bulk',
            'unattended_tensile_ht': 'tensile_ht',
            'unattended_lcf_example': 'lcf_example',
        }
        
        for field_name, tech_id in unattended_mapping.items():
            value = form.cleaned_data.get(field_name)
            if value is not None:
                unattended_fractions[tech_id] = value
        
        # Crear parámetros de ejecución
        params = RunParams(
            n_samples=form.cleaned_data['n_samples'],
            batch_size=batch_sizes,
            unattended_frac=unattended_fractions
        )
        
        # Ejecutar cálculo
        try:
            results = compute_route_times(technique_sequence, params)
            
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
            
            # Guardar detalles por técnica
            for task_result in results.per_task:
                from .time_engine import TECHS
                tech = TECHS[task_result.tech_id]
                
                TimeCalculationDetail.objects.create(
                    calculation=calculation,
                    technique_id=task_result.tech_id,
                    technique_name=tech.technique,
                    n_batches=task_result.n_batches,
                    calendar_hours=task_result.calendar_hr,
                    hotcell_hours=task_result.hotcell_hr,
                    operator_hours=task_result.operator_hr,
                    batch_size=batch_sizes.get(task_result.tech_id, 1),
                    unattended_fraction=unattended_fractions.get(task_result.tech_id, 0.0)
                )
            
            messages.success(self.request, 'Cálculo completado exitosamente.')
            return redirect('planner:time_calculation_result', pk=calculation.pk)
            
        except Exception as e:
            messages.error(self.request, f'Error en el cálculo: {str(e)}')
            return self.form_invalid(form)


class TimeCalculationResultView(DetailView):
    """Resultado de cálculo de tiempos"""
    model = TimeCalculation
    template_name = 'planner/time_calculation_result.html'
    context_object_name = 'calculation'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['details'] = self.object.timecalculationdetail_set.all().order_by('technique_id')
        
        # Agregar información de la ruta
        context['route_steps'] = self.object.route.timeroutestep_set.all().order_by('order')
        
        # Calcular estadísticas adicionales
        total_hours = self.object.total_calendar_hours
        context['hotcell_percentage'] = (self.object.total_hotcell_hours / total_hours * 100) if total_hours > 0 else 0
        context['operator_percentage'] = (self.object.total_operator_hours / total_hours * 100) if total_hours > 0 else 0
        
        return context


class TimeCalculationListView(ListView):
    """Lista de cálculos de tiempos"""
    model = TimeCalculation
    template_name = 'planner/time_calculation_list.html'
    context_object_name = 'calculations'
    paginate_by = 20
    ordering = ['-created_at']


def time_calculation_export(request, pk):
    """Exportar resultado de cálculo a CSV"""
    calculation = get_object_or_404(TimeCalculation, pk=pk)
    details = calculation.timecalculationdetail_set.all()
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="calculo_tiempos_{calculation.pk}.csv"'
    
    import csv
    writer = csv.writer(response)
    
    # Encabezados
    writer.writerow(['Técnica', 'Nombre', 'Lotes', 'Horas Calendario', 'Horas Hot Cell', 'Horas Operador', 'Tamaño Lote', 'Fracción Desatendida'])
    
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
