from django.urls import path

from . import views

app_name = "labs"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("laboratorios/", views.LaboratoryListView.as_view(), name="laboratory-list"),
    path("laboratorios/nuevo/", views.LaboratoryCreateView.as_view(), name="laboratory-create"),
    path("laboratorios/<int:pk>/", views.LaboratoryDetailView.as_view(), name="laboratory-detail"),
    path("laboratorios/<int:pk>/editar/", views.LaboratoryUpdateView.as_view(), name="laboratory-update"),
    path("celdas/<int:pk>/", views.HotCellDetailView.as_view(), name="hotcell-detail"),
    path("celdas/<int:pk>/editar/", views.HotCellUpdateView.as_view(), name="hotcell-update"),
    path("tecnicas/", views.TechniqueListView.as_view(), name="technique-list"),
    path("tecnicas/nueva/", views.TechniqueCreateView.as_view(), name="technique-create"),
    path("tecnicas/<int:pk>/", views.TechniqueDetailView.as_view(), name="technique-detail"),
    path("tecnicas/<int:pk>/editar/", views.TechniqueUpdateView.as_view(), name="technique-update"),
    path("equipos/", views.EquipmentListView.as_view(), name="equipment-list"),
    path("equipos/nuevo/", views.EquipmentCreateView.as_view(), name="equipment-create"),
    path("equipos/<int:pk>/", views.EquipmentDetailView.as_view(), name="equipment-detail"),
    path("equipos/<int:pk>/editar/", views.EquipmentUpdateView.as_view(), name="equipment-update"),
    path("escenarios/", views.ScenarioListView.as_view(), name="scenario-list"),
    path("escenarios/nuevo/", views.ScenarioCreateView.as_view(), name="scenario-create"),
    path("escenarios/<int:pk>/", views.ScenarioDetailView.as_view(), name="scenario-detail"),
    path("escenarios/<int:pk>/editar/", views.ScenarioUpdateView.as_view(), name="scenario-update"),
    path(
        "escenarios/<int:scenario_pk>/pasos/nuevo/",
        views.ScenarioStepCreateView.as_view(),
        name="scenariostep-create",
    ),
    path("pasos/<int:pk>/editar/", views.ScenarioStepUpdateView.as_view(), name="scenariostep-update"),
    path("pasos/<int:pk>/eliminar/", views.ScenarioStepDeleteView.as_view(), name="scenariostep-delete"),
    path("simulacion/", views.SimulationView.as_view(), name="simulation"),
]
