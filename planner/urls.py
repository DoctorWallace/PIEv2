from django.urls import path
from . import api, views

app_name = 'planner'

urlpatterns = [
    # Dashboard principal
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('about/', views.about_view, name='about'),
    
    # Demo en inglés
    path('demo-english/', views.demo_english_view, name='demo_english'),
    
    # Gestión de Técnicas
    path('techniques/', views.TechniqueListView.as_view(), name='technique_list'),
    path('techniques/create/', views.TechniqueCreateView.as_view(), name='technique_create'),
    path('techniques/<int:pk>/edit/', views.TechniqueUpdateView.as_view(), name='technique_update'),
    path('techniques/<int:pk>/delete/', views.TechniqueDeleteView.as_view(), name='technique_delete'),
    
    # Excel para Técnicas
    path('techniques/export-excel/', views.technique_export_excel, name='technique_export_excel'),
    path('techniques/import-excel/', views.technique_import_excel, name='technique_import_excel'),
    path('techniques/bulk-edit/', views.technique_bulk_edit, name='technique_bulk_edit'),
    path('techniques/bulk-edit/data/', views.technique_bulk_edit_data, name='technique_bulk_edit_data'),
    
    # Gestión de Laboratorios
    path('labs/', views.LabListView.as_view(), name='lab_list'),
    path('labs/create/', views.LabCreateView.as_view(), name='lab_create'),
    path('labs/<int:pk>/edit/', views.LabUpdateView.as_view(), name='lab_update'),
    path('labs/<int:pk>/delete/', views.LabDeleteView.as_view(), name='lab_delete'),
    path('labs/<int:pk>/layout/', views.LabLayoutEditorView.as_view(), name='lab_layout_editor'),
    
    # Gestión de Escenarios
    path('scenarios/', views.ScenarioListView.as_view(), name='scenario_list'),
    path('scenarios/create/', views.ScenarioCreateView.as_view(), name='scenario_create'),
    path('scenarios/<int:pk>/', views.ScenarioDetailView.as_view(), name='scenario_detail'),
    path('scenarios/<int:pk>/edit/', views.ScenarioUpdateView.as_view(), name='scenario_update'),
    path('scenarios/<int:pk>/delete/', views.ScenarioDeleteView.as_view(), name='scenario_delete'),
    
    # Asignaciones
    path('allocations/', views.allocation_view, name='allocation_view'),
    path('allocations/<int:scenario_id>/', views.allocation_view, name='allocation_view_scenario'),
    path('labs/<int:lab_id>/internal-route/', views.InternalRouteEditView.as_view(), name='lab_internal_route'),
    
    # Cálculos
    path('calculations/', views.calculation_view, name='calculation_view'),
    path('calculations/result/<int:result_id>/', views.calculation_result_view, name='calculation_result'),
    
    # Gestión de datos
    path('data-management/', views.data_management_view, name='data_management'),
    path('import-csv/', views.import_csv_view, name='import_csv'),
    path('export-csv/', views.export_csv_view, name='export_csv'),
    
    # APIs AJAX
    path('api/techniques-for-lab/<int:lab_id>/', views.get_techniques_for_lab, name='api_techniques_for_lab'),
    path('api/labs-for-scenario/<int:scenario_id>/', views.get_labs_for_scenario, name='api_labs_for_scenario'),
    path('api/labs/<int:lab_id>/graph/', api.lab_graph_view, name='api_lab_graph'),
    path('api/schedule/fcfs/', api.schedule_fcfs_api, name='api_schedule_fcfs'),
    
    # ===== NUEVAS ENTIDADES =====
    
    # Gestión de Hot Cells
    path('hotcells/', views.HotCellListView.as_view(), name='hotcell_list'),
    path('hotcells/create/', views.HotCellCreateView.as_view(), name='hotcell_create'),
    path('hotcells/<int:pk>/edit/', views.HotCellUpdateView.as_view(), name='hotcell_update'),
    path('hotcells/<int:pk>/delete/', views.HotCellDeleteView.as_view(), name='hotcell_delete'),
    path('hotcells/builder/', views.hotcell_builder_view, name='hotcell_builder'),
    path('hotcells/builder/<int:hotcell_id>/', views.hotcell_builder_view, name='hotcell_builder_detail'),
    
    # Gestión de Celdas
    path('cells/', views.CellListView.as_view(), name='cell_list'),
    path('cells/create/', views.CellCreateView.as_view(), name='cell_create'),
    path('cells/<int:pk>/edit/', views.CellUpdateView.as_view(), name='cell_update'),
    path('cells/<int:pk>/delete/', views.CellDeleteView.as_view(), name='cell_delete'),
    
    # Gestión de Recursos
    path('resources/', views.ResourceListView.as_view(), name='resource_list'),
    path('resources/create/', views.ResourceCreateView.as_view(), name='resource_create'),
    path('resources/<int:pk>/edit/', views.ResourceUpdateView.as_view(), name='resource_update'),
    path('resources/<int:pk>/delete/', views.ResourceDeleteView.as_view(), name='resource_delete'),
    
    # Gestión de Planes de Proceso
    path('processplans/', views.ProcessPlanListView.as_view(), name='processplan_list'),
    path('processplans/create/', views.ProcessPlanCreateView.as_view(), name='processplan_create'),
    path('processplans/<int:pk>/edit/', views.ProcessPlanUpdateView.as_view(), name='processplan_update'),
    path('processplans/<int:pk>/delete/', views.ProcessPlanDeleteView.as_view(), name='processplan_delete'),
    path('processplans/designer/', views.process_plan_designer_view, name='process_plan_designer'),
    path('processplans/designer/<int:plan_id>/', views.process_plan_designer_view, name='process_plan_designer_detail'),
    
    # Gestión de Pasos de Proceso
    path('processsteps/', views.ProcessStepListView.as_view(), name='processstep_list'),
    path('processsteps/create/', views.ProcessStepCreateView.as_view(), name='processstep_create'),
    path('processsteps/<int:pk>/edit/', views.ProcessStepUpdateView.as_view(), name='processstep_update'),
    path('processsteps/<int:pk>/delete/', views.ProcessStepDeleteView.as_view(), name='processstep_delete'),
    
    # Gestión de Lotes de Muestras
    path('samplebatches/', views.SampleBatchListView.as_view(), name='samplebatch_list'),
    path('samplebatches/create/', views.SampleBatchCreateView.as_view(), name='samplebatch_create'),
    path('samplebatches/<int:pk>/edit/', views.SampleBatchUpdateView.as_view(), name='samplebatch_update'),
    path('samplebatches/<int:pk>/delete/', views.SampleBatchDeleteView.as_view(), name='samplebatch_delete'),
    
    # Programación Optimizada
    path('scheduling/fcfs/<int:scenario_id>/', views.scheduling_fcfs_view, name='scheduling_fcfs'),
    path('scheduling/fcfs/<int:scenario_id>/csv/', views.scheduling_fcfs_csv, name='scheduling_fcfs_csv'),
    path('scheduling/', views.scheduling_view, name='scheduling'),
    path('scheduling/result/<int:result_id>/', views.scheduling_result_view, name='scheduling_result'),
    path('scheduling/calendar/', views.scheduling_calendar_view, name='scheduling_calendar'),
    
    # ===== MOTOR DE TIEMPOS =====
    
    # Gestión de Rutas de Tiempos
    path('time-routes/', views.TimeRouteListView.as_view(), name='time_route_list'),
    path('time-routes/create/', views.TimeRouteCreateView.as_view(), name='time_route_create'),
    path('time-routes/<int:pk>/', views.TimeRouteDetailView.as_view(), name='time_route_detail'),
    path('time-routes/<int:pk>/edit/', views.TimeRouteUpdateView.as_view(), name='time_route_update'),
    path('time-routes/<int:pk>/delete/', views.TimeRouteDeleteView.as_view(), name='time_route_delete'),
    path('time-routes/builder/', views.TimeRouteBuilderView.as_view(), name='time_route_builder'),
    
    # Cálculo de Tiempos
    path('time-calculation/', views.TimeCalculationView.as_view(), name='time_calculation'),
    path('time-calculation/result/<int:pk>/', views.TimeCalculationResultView.as_view(), name='time_calculation_result'),
    path('time-calculation/list/', views.TimeCalculationListView.as_view(), name='time_calculation_list'),
    path('time-calculation/export/<int:pk>/', views.time_calculation_export, name='time_calculation_export'),
    
    # Nuevas URLs para la estructura mejorada (temporalmente comentadas)
    # path('routes/', views.route_builder, name='route_builder'),
    # path('compare/', views.scenario_compare, name='scenario_compare'),
]
