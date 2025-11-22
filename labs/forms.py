from __future__ import annotations

from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError

from .models import Equipment, HotCell, Laboratory, Scenario, ScenarioStep, Technique, TransferPath


def validate_non_negative_duration(value: timedelta) -> None:
    if value is not None and value.total_seconds() < 0:
        raise ValidationError("El tiempo no puede ser negativo.")


class LaboratoryForm(forms.ModelForm):
    class Meta:
        model = Laboratory
        fields = ["name", "location", "description", "num_cells"]

    def clean_num_cells(self) -> int:
        num = self.cleaned_data["num_cells"]
        if num < 0:
            raise ValidationError("El número de celdas no puede ser negativo.")
        return num


class HotCellForm(forms.ModelForm):
    class Meta:
        model = HotCell
        fields = ["laboratory", "name", "shielding_level", "capacity_samples", "notes"]

    def clean_capacity_samples(self) -> int:
        capacity = self.cleaned_data["capacity_samples"]
        if capacity < 1:
            raise ValidationError("La capacidad debe ser al menos 1.")
        return capacity


class TechniqueForm(forms.ModelForm):
    class Meta:
        model = Technique
        fields = ["name", "description", "sample_type", "setup_time", "test_time", "post_time"]
        help_texts = {
            "setup_time": "Formato hh:mm:ss. Se aplica por muestra en esta versión.",
            "test_time": "Formato hh:mm:ss.",
            "post_time": "Opcional. Formato hh:mm:ss.",
        }

    def clean_setup_time(self) -> timedelta:
        value = self.cleaned_data["setup_time"]
        validate_non_negative_duration(value)
        return value

    def clean_test_time(self) -> timedelta:
        value = self.cleaned_data["test_time"]
        validate_non_negative_duration(value)
        return value

    def clean_post_time(self) -> timedelta | None:
        value = self.cleaned_data.get("post_time")
        if value:
            validate_non_negative_duration(value)
        return value


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ["name", "description", "equipment_type", "hot_cell", "techniques"]
        widgets = {"techniques": forms.CheckboxSelectMultiple}


class ScenarioForm(forms.ModelForm):
    class Meta:
        model = Scenario
        fields = ["name", "laboratory", "sample_type", "num_samples", "arrival_delay"]
        help_texts = {"arrival_delay": "Tiempo desde irradiación hasta llegada al laboratorio."}

    def clean_num_samples(self) -> int:
        num = self.cleaned_data["num_samples"]
        if num < 1:
            raise ValidationError("Debe haber al menos 1 muestra.")
        return num


class ScenarioStepForm(forms.ModelForm):
    class Meta:
        model = ScenarioStep
        fields = ["scenario", "order", "technique", "hot_cell"]
        widgets = {"scenario": forms.HiddenInput}

    def clean_order(self) -> int:
        order = self.cleaned_data["order"]
        if order < 1:
            raise ValidationError("El orden debe empezar en 1.")
        return order


class TransferPathForm(forms.ModelForm):
    class Meta:
        model = TransferPath
        fields = ["laboratory", "origin_cell", "destination_cell", "transfer_time"]
        widgets = {"laboratory": forms.HiddenInput}

    def clean_transfer_time(self) -> timedelta:
        value = self.cleaned_data["transfer_time"]
        validate_non_negative_duration(value)
        return value


class SimulationForm(forms.Form):
    scenario = forms.ModelChoiceField(queryset=Scenario.objects.all())
    num_samples = forms.IntegerField(min_value=1, required=False, help_text="Vacío = usar valor del escenario.")
