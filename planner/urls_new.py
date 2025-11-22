from django.urls import path
from . import views_new as views

app_name = "planner"
urlpatterns = [
    path("routes/", views.route_builder, name="route_builder"),
    path("compare/", views.scenario_compare, name="scenario_compare"),
]
