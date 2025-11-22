from __future__ import annotations

from typing import Any, Dict

from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
    DeleteView,
)

from .forms import (
    EquipmentForm,
    HotCellForm,
    LaboratoryForm,
    ScenarioForm,
    ScenarioStepForm,
    SimulationForm,
    TechniqueForm,
    TransferPathForm,
)
from .models import Equipment, HotCell, Laboratory, Scenario, ScenarioStep, Technique
from .services import simulate_scenario


class DashboardView(TemplateView):
    template_name = "labs/dashboard.html"

    def get_context_data(self, **kwargs: Any) -> Dict[str, Any]:
        ctx = super().get_context_data(**kwargs)
        ctx["lab_count"] = Laboratory.objects.count()
        ctx["scenario_count"] = Scenario.objects.count()
        ctx["technique_count"] = Technique.objects.count()
        ctx["equipment_count"] = Equipment.objects.count()
        ctx["scenarios"] = Scenario.objects.select_related("laboratory")[:5]
        return ctx


class LaboratoryListView(ListView):
    model = Laboratory
    template_name = "labs/laboratory_list.html"


class LaboratoryCreateView(CreateView):
    model = Laboratory
    form_class = LaboratoryForm
    template_name = "labs/laboratory_form.html"
    # Namespaced URL keeps reverse matching aligned with app_name.
    success_url = reverse_lazy("labs:laboratory-list")


class LaboratoryUpdateView(UpdateView):
    model = Laboratory
    form_class = LaboratoryForm
    template_name = "labs/laboratory_form.html"

    def get_success_url(self) -> str:
        return reverse("labs:laboratory-detail", kwargs={"pk": self.object.pk})


class LaboratoryDetailView(DetailView):
    model = Laboratory
    template_name = "labs/laboratory_detail.html"

    def get_context_data(self, **kwargs: Any) -> Dict[str, Any]:
        ctx = super().get_context_data(**kwargs)
        ctx["cells"] = self.object.cells.all()
        ctx["transfer_paths"] = self.object.transfer_paths.select_related(
            "origin_cell", "destination_cell"
        )
        form = kwargs.get("transfer_form", TransferPathForm(initial={"laboratory": self.object}))
        # Limit selectable cells to this laboratory for clarity.
        form.fields["origin_cell"].queryset = self.object.cells.all()
        form.fields["destination_cell"].queryset = self.object.cells.all()
        ctx["transfer_form"] = form
        return ctx

    def post(self, request, *args, **kwargs):
        """
        Allow adding transfer paths directly from the detail screen to keep UX simple.
        """
        self.object = self.get_object()
        form = TransferPathForm(request.POST, initial={"laboratory": self.object})
        form.fields["origin_cell"].queryset = self.object.cells.all()
        form.fields["destination_cell"].queryset = self.object.cells.all()
        if form.is_valid():
            form.save()
            return redirect("labs:laboratory-detail", pk=self.object.pk)
        context = self.get_context_data(transfer_form=form)
        return self.render_to_response(context)


class HotCellDetailView(DetailView):
    model = HotCell
    template_name = "labs/hotcell_detail.html"


class HotCellUpdateView(UpdateView):
    model = HotCell
    form_class = HotCellForm
    template_name = "labs/hotcell_form.html"

    def get_success_url(self) -> str:
        return reverse("labs:hotcell-detail", kwargs={"pk": self.object.pk})


class TechniqueListView(ListView):
    model = Technique
    template_name = "labs/technique_list.html"


class TechniqueCreateView(CreateView):
    model = Technique
    form_class = TechniqueForm
    template_name = "labs/technique_form.html"
    success_url = reverse_lazy("labs:technique-list")


class TechniqueUpdateView(UpdateView):
    model = Technique
    form_class = TechniqueForm
    template_name = "labs/technique_form.html"

    def get_success_url(self) -> str:
        return reverse("labs:technique-list")


class TechniqueDetailView(DetailView):
    model = Technique
    template_name = "labs/technique_detail.html"


class EquipmentListView(ListView):
    model = Equipment
    template_name = "labs/equipment_list.html"


class EquipmentDetailView(DetailView):
    model = Equipment
    template_name = "labs/equipment_detail.html"


class EquipmentCreateView(CreateView):
    model = Equipment
    form_class = EquipmentForm
    template_name = "labs/equipment_form.html"
    success_url = reverse_lazy("labs:equipment-list")


class EquipmentUpdateView(UpdateView):
    model = Equipment
    form_class = EquipmentForm
    template_name = "labs/equipment_form.html"

    def get_success_url(self) -> str:
        return reverse("labs:equipment-detail", kwargs={"pk": self.object.pk})


class ScenarioListView(ListView):
    model = Scenario
    template_name = "labs/scenario_list.html"


class ScenarioDetailView(DetailView):
    model = Scenario
    template_name = "labs/scenario_detail.html"

    def get_context_data(self, **kwargs: Any) -> Dict[str, Any]:
        ctx = super().get_context_data(**kwargs)
        ctx["steps"] = self.object.steps.select_related("technique", "hot_cell").order_by("order")
        return ctx


class ScenarioCreateView(CreateView):
    model = Scenario
    form_class = ScenarioForm
    template_name = "labs/scenario_form.html"
    success_url = reverse_lazy("labs:scenario-list")


class ScenarioUpdateView(UpdateView):
    model = Scenario
    form_class = ScenarioForm
    template_name = "labs/scenario_form.html"

    def get_success_url(self) -> str:
        return reverse("labs:scenario-detail", kwargs={"pk": self.object.pk})


class ScenarioStepCreateView(CreateView):
    model = ScenarioStep
    form_class = ScenarioStepForm
    template_name = "labs/scenario_step_form.html"

    def get_initial(self) -> Dict[str, Any]:
        initial = super().get_initial()
        scenario_id = self.kwargs.get("scenario_pk")
        initial["scenario"] = scenario_id
        return initial

    def get_form_kwargs(self) -> Dict[str, Any]:
        kwargs = super().get_form_kwargs()
        scenario_id = self.kwargs.get("scenario_pk")
        kwargs["initial"] = kwargs.get("initial", {})
        kwargs["initial"].update({"scenario": scenario_id})
        return kwargs

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        scenario = Scenario.objects.get(pk=self.kwargs.get("scenario_pk"))
        form.fields["hot_cell"].queryset = scenario.laboratory.cells.all()
        form.fields["technique"].queryset = Technique.objects.filter(
            Q(sample_type=scenario.sample_type) | Q(sample_type__isnull=True)
        )
        return form

    def form_valid(self, form):
        scenario = Scenario.objects.get(pk=self.kwargs.get("scenario_pk"))
        form.instance.scenario = scenario
        return super().form_valid(form)

    def get_success_url(self) -> str:
        return reverse("labs:scenario-detail", kwargs={"pk": self.kwargs.get("scenario_pk")})


class ScenarioStepUpdateView(UpdateView):
    model = ScenarioStep
    form_class = ScenarioStepForm
    template_name = "labs/scenario_step_form.html"

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        scenario = self.object.scenario
        form.fields["hot_cell"].queryset = scenario.laboratory.cells.all()
        form.fields["technique"].queryset = Technique.objects.filter(
            Q(sample_type=scenario.sample_type) | Q(sample_type__isnull=True)
        )
        return form

    def get_success_url(self) -> str:
        return reverse("labs:scenario-detail", kwargs={"pk": self.object.scenario.pk})


class ScenarioStepDeleteView(DeleteView):
    model = ScenarioStep
    template_name = "labs/scenario_step_confirm_delete.html"

    def get_success_url(self) -> str:
        return reverse("labs:scenario-detail", kwargs={"pk": self.object.scenario.pk})


class SimulationView(FormView):
    template_name = "labs/simulation.html"
    form_class = SimulationForm

    def get_initial(self) -> Dict[str, Any]:
        initial = super().get_initial()
        scenario_id = self.request.GET.get("scenario")
        if scenario_id:
            try:
                scenario = Scenario.objects.get(pk=scenario_id)
                initial["scenario"] = scenario
                initial["num_samples"] = scenario.num_samples
            except Scenario.DoesNotExist:
                pass
        return initial

    def form_valid(self, form):
        scenario = form.cleaned_data["scenario"]
        num_samples = form.cleaned_data.get("num_samples") or scenario.num_samples
        result = simulate_scenario(scenario, num_samples)
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)
