from django import forms
from django.forms import inlineformset_factory
from .models import (
    Technique,
    Lab,
    LabUnit,
    Scenario,
    Allocation,
    WorkCell,
    Property,
    Coverage,
    Synergy,
    Logistics,
    Weight,
    CalculationResult,
    HotCell,
    Cell,
    Resource,
    ProcessPlan,
    ProcessStep,
    SampleBatch,
    Changeover,
    Transport,
    SchedulingResult,
    SampleSchedule,
    TimeRoute,
    TimeRouteStep,
    TimeCalculation,
    TimeCalculationDetail,
    LabHotCell,
    StageDefinition,
    AllocationRoute,
    AllocationStep,
)


class StageDefinitionForm(forms.ModelForm):
    class Meta:
        model = StageDefinition
        fields = ['name', 'display_order', 'description']
        labels = {
            'name': 'Stage name',
            'display_order': 'Display order',
            'description': 'Description (optional)',
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Reception and unpacking'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'step': '1'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class TechniqueForm(forms.ModelForm):
    hotcell = forms.TypedChoiceField(
        label="Hot cell required?",
        choices=(('True', 'Yes'), ('False', 'No')),
        coerce=lambda value: value == 'True',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        empty_value=False,
    )

    class Meta:
        model = Technique
        fields = [
            'technique',
            'category',
            'stage',
            'tech_type',
            'duration_hr',
            'setup_hr',
            'hotcell',
            'default_unattended_fraction',
            'notes',
        ]
        labels = {
            'technique': 'Technique name',
            'category': 'Category (optional)',
            'stage': 'Stage',
            'tech_type': 'Technique family',
            'duration_hr': 'Duration (hours)',
            'setup_hr': 'Setup time (hours)',
            'default_unattended_fraction': 'Unattended fraction',
            'notes': 'Notes',
        }
        widgets = {
            'stage': forms.Select(attrs={'class': 'form-select'}),
            'tech_type': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'duration_hr': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'setup_hr': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'default_unattended_fraction': forms.NumberInput(
                attrs={'step': '0.05', 'min': '0', 'max': '1'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk is not None:
            self.fields['hotcell'].initial = 'True' if self.instance.hotcell else 'False'
        else:
            self.fields['hotcell'].initial = 'False'

        stage_choices = [(name, name) for name in StageDefinition.ordered_names()]
        if self.instance and self.instance.stage and self.instance.stage not in [choice[0] for choice in stage_choices]:
            stage_choices.append((self.instance.stage, self.instance.stage))
        self.fields['stage'].choices = stage_choices


class LabForm(forms.ModelForm):
    class Meta:
        model = Lab
        fields = [
            'name',
            'country',
            'type',
            'is_hotcell',
            'working_hours_per_day',
            'oee',
            'bureaucracy_days',
            'distance_km',
            'base_risk',
            'hot_cells_count',
            'medium_hot_cells_count',
            'cold_cells_count',
            'notes',
        ]
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'working_hours_per_day': forms.NumberInput(attrs={'step': '0.5', 'min': '1', 'max': '24'}),
            'oee': forms.NumberInput(attrs={'step': '0.05', 'min': '0.1', 'max': '1.0'}),
            'base_risk': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'bureaucracy_days': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'distance_km': forms.NumberInput(attrs={'step': '1', 'min': '0'}),
            'hot_cells_count': forms.NumberInput(attrs={'step': '1', 'min': '0'}),
            'medium_hot_cells_count': forms.NumberInput(attrs={'step': '1', 'min': '0'}),
            'cold_cells_count': forms.NumberInput(attrs={'step': '1', 'min': '0'}),
        }


class LabUnitForm(forms.ModelForm):
    class Meta:
        model = LabUnit
        fields = '__all__'
        widgets = {
            'machines': forms.NumberInput(attrs={'min': '0'}),
        }


class ScenarioForm(forms.ModelForm):
    class Meta:
        model = Scenario
        fields = [
            'name',
            'labs',
            'route',
            'n_samples',
            'hotcell_config',
            'description',
            'ship_days_between_stages',
            'base_risk',
        ]
        widgets = {
            'labs': forms.SelectMultiple(attrs={'class': 'form-select'}),
            'route': forms.Select(attrs={'class': 'form-select'}),
            'hotcell_config': forms.Select(attrs={'class': 'form-select'}),
            'n_samples': forms.NumberInput(attrs={'min': '1', 'step': '1'}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'ship_days_between_stages': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'base_risk': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['route'].required = True


class AllocationForm(forms.ModelForm):
    class Meta:
        model = Allocation
        fields = '__all__'
        widgets = {
            'samples': forms.NumberInput(attrs={'min': '0'}),
        }


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = '__all__'
        widgets = {
            'weight_vp': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
        }


class CoverageForm(forms.ModelForm):
    class Meta:
        model = Coverage
        fields = '__all__'
        widgets = {
            'coverage': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
        }


class SynergyForm(forms.ModelForm):
    class Meta:
        model = Synergy
        fields = '__all__'
        widgets = {
            's_value': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
        }


class LogisticsForm(forms.ModelForm):
    class Meta:
        model = Logistics
        fields = '__all__'
        widgets = {
            'ship_days': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'docs_days': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'customs': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'risk_penalty': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }


class WeightForm(forms.ModelForm):
    class Meta:
        model = Weight
        fields = '__all__'
        widgets = {
            'w_info': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'w_time': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'w_cell': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'w_risk': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'n0': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        w_info = cleaned_data.get('w_info', 0)
        w_time = cleaned_data.get('w_time', 0)
        w_cell = cleaned_data.get('w_cell', 0)
        w_risk = cleaned_data.get('w_risk', 0)
        
        total = w_info + w_time + w_cell + w_risk
        if abs(total - 1.0) > 0.01:
            raise forms.ValidationError("The sum of the weights must be equal to 1.0")
        
        return cleaned_data


class CalculationForm(forms.Form):
    scenario = forms.ModelChoiceField(
        queryset=Scenario.objects.all(),
        empty_label="Select scenario",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    weight_set = forms.ModelChoiceField(
        queryset=Weight.objects.all(),
        empty_label="Select weight set",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    synergy_cap = forms.FloatField(
        initial=0.45,
        min_value=0.0,
        max_value=1.0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.05'})
    )


# FormSets for batch editing
LabUnitFormSet = inlineformset_factory(
    Lab, LabUnit, 
    form=LabUnitForm,
    extra=1,
    can_delete=True
)


class LabHotCellForm(forms.ModelForm):
    class Meta:
        model = LabHotCell
        fields = [
            'name',
            'cell_type',
            'capacity_process',
            'capacity_storage',
            'techniques',
            'notes',
        ]
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
            'techniques': forms.SelectMultiple(attrs={'class': 'form-select', 'size': 5}),
            'capacity_process': forms.NumberInput(attrs={'min': '1'}),
            'capacity_storage': forms.NumberInput(attrs={'min': '0'}),
            'cell_type': forms.Select(attrs={'class': 'form-select'}),
        }


class WorkCellForm(forms.ModelForm):
    """Formulario individual de WorkCell ligado a un laboratorio."""

    techniques = forms.ModelMultipleChoiceField(
        queryset=Technique.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Técnicas",
    )

    class Meta:
        model = WorkCell
        fields = [
            "name",
            "radiation_level",
            "pos_x",
            "pos_y",
            "capacity",
            "techniques",
            "other_techniques",
        ]
        widgets = {
            "pos_x": forms.NumberInput(attrs={"step": "1"}),
            "pos_y": forms.NumberInput(attrs={"step": "1"}),
            "capacity": forms.NumberInput(attrs={"min": "1"}),
            "other_techniques": forms.TextInput(attrs={"class": "form-control"}),
        }


WorkCellFormSet = inlineformset_factory(
    Lab,
    WorkCell,
    form=WorkCellForm,
    extra=0,
    can_delete=False,
)


class AllocationRouteForm(forms.ModelForm):
    class Meta:
        model = AllocationRoute
        fields = ["sample_type", "name", "notes"]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class AllocationStepForm(forms.ModelForm):
    class Meta:
        model = AllocationStep
        fields = ["order", "workcell", "technique", "is_storage", "notes"]
        widgets = {
            "order": forms.NumberInput(attrs={"min": "1", "step": "1", "style": "width: 90px;"}),
            "notes": forms.TextInput(attrs={"class": "form-control"}),
        }


def build_allocation_step_formset(route: AllocationRoute, data=None):
    """Formset ligado a una ruta interna; filtra celdas por lab."""

    qs_cells = WorkCell.objects.filter(lab=route.lab)
    FormSet = inlineformset_factory(
        AllocationRoute,
        AllocationStep,
        form=AllocationStepForm,
        extra=1,
        can_delete=True,
    )
    formset = FormSet(data=data, instance=route)
    for form in formset.forms:
        form.fields["workcell"].queryset = qs_cells
        form.fields["technique"].queryset = Technique.objects.all()
    return formset

LabHotCellFormSet = inlineformset_factory(
    Lab,
    LabHotCell,
    form=LabHotCellForm,
    extra=2,
    can_delete=True,
)

AllocationFormSet = inlineformset_factory(
    Scenario, Allocation,
    form=AllocationForm,
    extra=1,
    can_delete=True
)

CoverageFormSet = inlineformset_factory(
    Technique, Coverage,
    form=CoverageForm,
    extra=1,
    can_delete=True
)


# ===== FORMULARIOS PARA NUEVAS ENTIDADES =====

class HotCellForm(forms.ModelForm):
    class Meta:
        model = HotCell
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class CellForm(forms.ModelForm):
    class Meta:
        model = Cell
        fields = '__all__'
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'hours_per_day': forms.NumberInput(attrs={'step': '0.5', 'min': '1', 'max': '24'}),
            'oee': forms.NumberInput(attrs={'step': '0.05', 'min': '0.1', 'max': '1.0'}),
            'base_risk': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '1.0'}),
            'concurrent_slots': forms.NumberInput(attrs={'min': '1'}),
        }


class ResourceForm(forms.ModelForm):
    class Meta:
        model = Resource
        fields = '__all__'
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'machines': forms.NumberInput(attrs={'min': '1'}),
        }


class ProcessPlanForm(forms.ModelForm):
    class Meta:
        model = ProcessPlan
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class ProcessStepForm(forms.ModelForm):
    class Meta:
        model = ProcessStep
        fields = '__all__'
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
            'order': forms.NumberInput(attrs={'min': '1'}),
            'alt_group': forms.NumberInput(attrs={'min': '1'}),
        }


class SampleBatchForm(forms.ModelForm):
    class Meta:
        model = SampleBatch
        fields = '__all__'
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'sample_count': forms.NumberInput(attrs={'min': '1'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }


class ChangeoverForm(forms.ModelForm):
    class Meta:
        model = Changeover
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'setup_time_hours': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
        }


class TransportForm(forms.ModelForm):
    class Meta:
        model = Transport
        fields = '__all__'
        widgets = {
            'time_hours': forms.NumberInput(attrs={'step': '0.1', 'min': '0'}),
            'risk_penalty': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }


class SchedulingForm(forms.Form):
    """Form for optimized scheduling"""
    scenario = forms.ModelChoiceField(
        queryset=Scenario.objects.all(),
        empty_label="Select scenario",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    weight_set = forms.ModelChoiceField(
        queryset=Weight.objects.all(),
        empty_label="Select weight set",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    sample_batches = forms.ModelMultipleChoiceField(
        queryset=SampleBatch.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple,
        help_text="Select sample batches to schedule"
    )
    optimization_mode = forms.ChoiceField(
        choices=[
            ('supervised', 'Supervisado (respeta rutas impuestas)'),
            ('suggested', 'Sugerido (optimiza rutas)'),
            ('mixed', 'Mixto (algunos pasos fijos, otros libres)'),
        ],
        widget=forms.RadioSelect,
        initial='suggested'
    )
    time_limit = forms.IntegerField(
        initial=60,
        min_value=10,
        max_value=300,
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        help_text="Time limit for the solver (seconds)"
    )


# FormSets for batch editing
CellFormSet = inlineformset_factory(
    HotCell, Cell,
    form=CellForm,
    extra=1,
    can_delete=True
)

ResourceFormSet = inlineformset_factory(
    Cell, Resource,
    form=ResourceForm,
    extra=1,
    can_delete=True
)

ProcessStepFormSet = inlineformset_factory(
    ProcessPlan, ProcessStep,
    form=ProcessStepForm,
    extra=1,
    can_delete=True
)


# ===== FORMULARIOS PARA EL MOTOR DE TIEMPOS =====

class TimeRouteForm(forms.ModelForm):
    class Meta:
        model = TimeRoute
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class TimeRouteStepForm(forms.ModelForm):
    class Meta:
        model = TimeRouteStep
        fields = '__all__'
        widgets = {
            'order': forms.NumberInput(attrs={'min': '1'}),
            'default_batch_size': forms.NumberInput(attrs={'min': '1'}),
            'default_unattended_fraction': forms.NumberInput(
                attrs={'min': '0', 'max': '1', 'step': '0.05'}
            ),
            'cell': forms.Select(attrs={'class': 'form-select'}),
        }


class TimeCalculationForm(forms.ModelForm):
    class Meta:
        model = TimeCalculation
        fields = ['route', 'n_samples', 'calculation_notes']
        widgets = {
            'n_samples': forms.NumberInput(attrs={'min': '1'}),
            'calculation_notes': forms.Textarea(attrs={'rows': 3}),
        }


class TimeCalculationParametersForm(forms.Form):
    """Form for time calculation parameters"""
    n_samples = forms.IntegerField(
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label="Number of Samples"
    )
    
    available_hours_per_cell = forms.FloatField(
        min_value=1.0,
        initial=1200.0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '100'}),
        label="Available hours per cell (year)",
        help_text="Example: 6 h/day × 200 days = 1,200 h/year"
    )
    
    calculation_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Calculation Notes"
    )
    
    def __init__(self, *args, route=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.route = route
        self.dynamic_step_fields = []
        
        if not route:
            return
        
        steps = route.timeroutestep_set.all().select_related('technique').order_by('order')
        for step in steps:
            tech = step.technique
            batch_field = f"batch_size_{step.pk}"
            unattended_field = f"unattended_{step.pk}"
            batch_label = f"Batch size - {tech.technique}"
            unattended_label = f"Unattended fraction - {tech.technique}"
            
            self.fields[batch_field] = forms.IntegerField(
                min_value=1,
                initial=step.default_batch_size or 1,
                widget=forms.NumberInput(attrs={'class': 'form-control'}),
                label=batch_label
            )
            default_unatt = step.default_unattended_fraction
            if default_unatt is None:
                default_unatt = step.technique.default_unattended_fraction or 0.0
            self.fields[unattended_field] = forms.FloatField(
                min_value=0.0,
                max_value=1.0,
                initial=default_unatt,
                widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.05'}),
                label=unattended_label,
                required=False
            )
            
            self.dynamic_step_fields.append({
                'step': step,
                'batch_field': batch_field,
                'unattended_field': unattended_field,
            })


class TimeRouteBuilderForm(forms.Form):
    """Form to build analysis routes"""
    STAGE_ALIASES = {
        'initial_handling': ['1. Manejo inicial', '1. Initial Handling'],
        'machining': ['2. Seccionado', '2. Sectioning'],
        'metallography': ['3. Preparación metalográfica', '3. Metallographic preparation'],
        'mechanical': ['4. Ensayos mecánicos', '4. Mechanical testing'],
        'microstructure': ['5. Análisis microestructural', '5. Microstructural analysis'],
        'closure': ['6. Cierre y gestión', '6. Closure and management'],
    }
    
    route_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label="Nombre de la Ruta"
    )
    
    route_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label="Description"
    )
    
    # Technique selection per stage
    initial_handling = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="1. Manejo Inicial"
    )
    
    machining = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="2. Seccionado"
    )
    
    metallography = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="3. Metallographic Preparation"
    )
    
    mechanical = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="4. Mechanical Testing"
    )
    
    microstructure = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="5. Microstructural Analysis"
    )
    
    closure = forms.MultipleChoiceField(
        choices=[],
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="6. Closure and Management"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .time_engine import get_techniques_by_stage
        
        # Get technique options per stage
        stages = get_techniques_by_stage()
        
        # Configurar choices para cada etapa
        for field_name, aliases in self.STAGE_ALIASES.items():
            choices = []
            for stage_name in aliases:
                if stage_name in stages:
                    choices.extend(
                        (tech.pk, f"{tech.technique} [{tech.tech_id}]")
                        for tech in stages[stage_name]
                    )
            if choices:
                self.fields[field_name].choices = choices


# FormSets for batch editing
TimeRouteStepFormSet = inlineformset_factory(
    TimeRoute, TimeRouteStep,
    form=TimeRouteStepForm,
    extra=1,
    can_delete=True
)
