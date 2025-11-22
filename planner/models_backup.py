from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Technique(models.Model):
    """Analysis techniques / operations."""
    TECHNIQUE_CATEGORIES = [
        ('Mechanical', 'Mechanical'),
        ('Microstructural', 'Microstructural'),
        ('Chemical', 'Chemical'),
        ('Initial', 'Initial'),
    ]

    STAGE_CHOICES = [
        ('LOGISTIC', 'LOGISTIC'),
        ('Handling', 'Handling'),
        ('Property', 'Property'),
        ('Analysis', 'Analysis'),
    ]

    # Opcional (no obligatorio) para no romper migraciones antiguas
    tech_id = models.CharField(
        max_length=50,
        unique=False,
        null=True, blank=True,
        verbose_name="Technique ID",
        help_text="Short code for the technique (e.g., RECPT, DIM, TENSILE). (optional)"
    )

    name = models.CharField(
        max_length=120,
        verbose_name="Technique name",
        help_text="Human-readable name (e.g., Reception, Dimensional Metrology, Tensile)."
    )

    category = models.CharField(
        max_length=32,
        choices=TECHNIQUE_CATEGORIES,
        default='Initial',
        verbose_name="Category",
        help_text="Discipline or family of the technique."
    )

    stage = models.CharField(
        max_length=30,
        choices=STAGE_CHOICES,
        default='LOGISTIC',
        verbose_name="Stage",
        help_text="High-level stage used in planning."
    )

    planned_duration_hr = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name="Planned duration [h/sample]",
        help_text="Nominal processing time per sample, in hours."
    )

    setup_time_hr = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        verbose_name="Setup/changeover [h]",
        help_text="Typical setup time before the first sample or after a sequence change."
    )

    requires_hotcell = models.BooleanField(
        default=False,
        verbose_name="Requires Hot Cell",
        help_text="If true, this technique must be performed in a Hot Cell."
    )

    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Fixtures, contamination classes, specific requirements."
    )

    class Meta:
        verbose_name = "Technique"
        verbose_name_plural = "Techniques"
        ordering = ['id']  # ← temporal (antes ponía ['stage', 'name'])


    def __str__(self):
        # Usa 'name' si existe; si no, usa el antiguo campo 'technique' si está en la BD
        label = getattr(self, 'name', None) or getattr(self, 'technique', None) or 'Technique'
        code = getattr(self, 'tech_id', None)
        return f"{code or '-'}: {label}"







class Lab(models.Model):
    uid = models.UUIDField(
        default=uuid.uuid4, editable=False, unique=True,
        verbose_name="Lab UID",
        help_text="Auto-generated unique identifier for external references."
    )
    name = models.CharField(
        max_length=120,
        verbose_name="Lab name",
        help_text="Editable display name for the laboratory (e.g., 'Hot Cell CIEMAT')."
    )
    LAB_TYPES = [
        ("HotCell", "Hot Cell"),
        ("Conventional", "Conventional Lab"),
        ("External", "External Partner"),
    ]
    type = models.CharField(
        max_length=20, choices=LAB_TYPES, default="Conventional",
        verbose_name="Lab type", help_text="Category used for planning and logistics."
    )
    working_hours_per_day = models.FloatField(
        default=8.0, validators=[MinValueValidator(0), MaxValueValidator(24)],
        verbose_name="Working hours per day",
        help_text="Nominal daily availability (hours) before applying OEE."
    )
    oee = models.FloatField(
        default=0.85, validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Lab OEE",
        help_text="Availability/efficiency multiplier in [0,1] specific to this lab."
    )
    base_risk = models.FloatField(
        default=0.0, validators=[MinValueValidator(0)],
        verbose_name="Base risk",
        help_text="Baseline risk contribution intrinsic to this laboratory."
    )
    is_hotcell = models.BooleanField(
        default=False, verbose_name="Is Hot Cell",
        help_text="Mark this lab as a Hot Cell facility."
    )
    notes = models.TextField(
        blank=True, verbose_name="Notes",
        help_text="Constraints, access windows, radiation class, permits, etc."
    )
    class Meta:
        verbose_name = "Lab"
        verbose_name_plural = "Labs"
        ordering = ['name']
    def __str__(self):
        return self.name
    @property
    def productive_hours_per_day(self):
        return self.working_hours_per_day * self.oee


class LabUnit(models.Model):
    """Modelo para unidades/máquinas por laboratorio y técnica"""
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, verbose_name="Laboratorio")
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE, verbose_name="Técnica")
    machines = models.IntegerField(
        default=1,
        validators=[MinValueValidator(0)],
        verbose_name="Número de Máquinas"
    )
    
    class Meta:
        verbose_name = "Unidad de Laboratorio"
        verbose_name_plural = "Unidades de Laboratorio"
        unique_together = ['lab', 'technique']
    
    def __str__(self):
        return f"{self.lab} - {self.technique.tech_id} ({self.machines} máquinas)"


class Scenario(models.Model):
    """Modelo para escenarios de planificación"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Escenario")
    description = models.TextField(verbose_name="Descripción")
    ship_days_between_stages = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        verbose_name="Días de Envío entre Etapas"
    )
    base_risk = models.FloatField(
        default=0.1,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Riesgo Base"
    )
    
    class Meta:
        verbose_name = "Escenario"
        verbose_name_plural = "Escenarios"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Allocation(models.Model):
    """Modelo para asignaciones de muestras por laboratorio, técnica y escenario"""
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, verbose_name="Escenario")
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, verbose_name="Laboratorio")
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE, verbose_name="Técnica")
    samples = models.IntegerField(
        validators=[MinValueValidator(0)],
        verbose_name="Número de Muestras"
    )
    
    class Meta:
        verbose_name = "Asignación"
        verbose_name_plural = "Asignaciones"
        unique_together = ['scenario', 'lab', 'technique']
    
    def __str__(self):
        return f"{self.scenario} - {self.lab} - {self.technique.tech_id}: {self.samples} muestras"


class Property(models.Model):
    """Modelo para propiedades a analizar"""
    prop_id = models.CharField(max_length=50, unique=True, verbose_name="ID Propiedad")
    name = models.CharField(max_length=200, verbose_name="Nombre de la Propiedad")
    weight_vp = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Peso de Valor de Propiedad"
    )
    include = models.BooleanField(default=True, verbose_name="Incluir en Análisis")
    
    class Meta:
        verbose_name = "Propiedad"
        verbose_name_plural = "Propiedades"
        ordering = ['prop_id']
    
    def __str__(self):
        return f"{self.prop_id}: {self.name}"


class Coverage(models.Model):
    """Modelo para cobertura de propiedades por técnica"""
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE, verbose_name="Técnica")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, verbose_name="Propiedad")
    coverage = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Cobertura"
    )
    
    class Meta:
        verbose_name = "Cobertura"
        verbose_name_plural = "Coberturas"
        unique_together = ['technique', 'property']
    
    def __str__(self):
        return f"{self.technique.tech_id} - {self.property.prop_id}: {self.coverage:.2f}"


class Synergy(models.Model):
    """Modelo para sinergias entre técnicas"""
    tech1 = models.ForeignKey(Technique, on_delete=models.CASCADE, related_name='synergies_as_tech1', verbose_name="Técnica 1")
    tech2 = models.ForeignKey(Technique, on_delete=models.CASCADE, related_name='synergies_as_tech2', verbose_name="Técnica 2")
    s_value = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Valor de Sinergia"
    )
    
    class Meta:
        verbose_name = "Sinergia"
        verbose_name_plural = "Sinergias"
        unique_together = ['tech1', 'tech2']
    
    def __str__(self):
        return f"{self.tech1.tech_id} ↔ {self.tech2.tech_id}: {self.s_value:.2f}"


class Logistics(models.Model):
    """Modelo para logística entre laboratorios"""
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, verbose_name="Escenario")
    origen = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='logistics_origen', verbose_name="Origen")
    destino = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='logistics_destino', verbose_name="Destino")
    ship_days = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name="Días de Envío"
    )
    docs_days = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name="Días de Documentación"
    )
    customs = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        verbose_name="Días de Aduanas"
    )
    risk_penalty = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        verbose_name="Penalización de Riesgo"
    )
    
    class Meta:
        verbose_name = "Logística"
        verbose_name_plural = "Logísticas"
        unique_together = ['scenario', 'origen', 'destino']
    
    def __str__(self):
        return f"{self.scenario} - {self.origen} → {self.destino}"


class Weight(models.Model):
    """Modelo para pesos de objetivos"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Conjunto de Pesos")
    w_info = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Peso Información"
    )
    w_time = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Peso Tiempo"
    )
    w_cell = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Peso Hot Cell"
    )
    w_risk = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Peso Riesgo"
    )
    n0 = models.FloatField(
        default=3.0,
        validators=[MinValueValidator(0)],
        verbose_name="N0 (Normalización)"
    )
    
    class Meta:
        verbose_name = "Peso"
        verbose_name_plural = "Pesos"
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def clean(self):
        from django.core.exceptions import ValidationError
        total = self.w_info + self.w_time + self.w_cell + self.w_risk
        if abs(total - 1.0) > 0.01:  # Tolerancia pequeña para errores de punto flotante
            raise ValidationError("La suma de los pesos debe ser igual a 1.0")


# ===== NUEVOS MODELOS PARA EXTENSIONES =====

class HotCell(models.Model):
    """Modelo para Hot Cells (instalaciones principales)"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Hot Cell")
    description = models.TextField(blank=True, verbose_name="Descripción")
    location = models.CharField(max_length=200, blank=True, verbose_name="Ubicación")
    is_active = models.BooleanField(default=True, verbose_name="Activa")
    
    class Meta:
        verbose_name = "Hot Cell"
        verbose_name_plural = "Hot Cells"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Cell(models.Model):
    """Modelo para celdas/estaciones dentro de una Hot Cell"""
    CELL_TYPES = [
        ('Reception', 'Recepción'),
        ('Metrology', 'Metrología'),
        ('Dimensional', 'Dimensional'),
        ('Properties', 'Propiedades'),
        ('Storage', 'Almacenamiento'),
        ('Transfer', 'Transferencia'),
        ('Other', 'Otro'),
    ]
    
    hotcell = models.ForeignKey(HotCell, on_delete=models.CASCADE, verbose_name="Hot Cell")
    name = models.CharField(max_length=100, verbose_name="Nombre de Celda")
    cell_type = models.CharField(max_length=50, choices=CELL_TYPES, verbose_name="Tipo de Celda")
    oee = models.FloatField(
        default=0.7,
        validators=[MinValueValidator(0.1), MaxValueValidator(1.0)],
        verbose_name="OEE"
    )
    hours_per_day = models.FloatField(
        default=16.0,
        validators=[MinValueValidator(1), MaxValueValidator(24)],
        verbose_name="Horas por Día"
    )
    base_risk = models.FloatField(
        default=0.1,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        verbose_name="Riesgo Base"
    )
    is_active = models.BooleanField(default=True, verbose_name="Activa")
    notes = models.TextField(blank=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Celda"
        verbose_name_plural = "Celdas"
        unique_together = ['hotcell', 'name']
        ordering = ['hotcell', 'name']
    
    def __str__(self):
        return f"{self.hotcell.name} - {self.name}"
    
    @property
    def productive_hours_per_day(self):
        """Calcula las horas productivas por día"""
        return self.hours_per_day * self.oee


class Resource(models.Model):
    """Modelo para recursos/máquinas dentro de una celda"""
    RESOURCE_TYPES = [
        ('Manipulator', 'Manipulador'),
        ('Microscope', 'Microscopio Remoto'),
        ('Saw', 'Serradora'),
        ('Grinder', 'Esmeriladora'),
        ('Polisher', 'Pulidora'),
        ('Furnace', 'Horno'),
        ('Other', 'Otro'),
    ]
    
    cell = models.ForeignKey(Cell, on_delete=models.CASCADE, verbose_name="Celda")
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE, verbose_name="Técnica")
    resource_type = models.CharField(max_length=50, choices=RESOURCE_TYPES, verbose_name="Tipo de Recurso")
    machines = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Número de Máquinas"
    )
    is_active = models.BooleanField(default=True, verbose_name="Activa")
    notes = models.TextField(blank=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Recurso"
        verbose_name_plural = "Recursos"
        unique_together = ['cell', 'technique']
        ordering = ['cell', 'technique']
    
    def __str__(self):
        return f"{self.cell} - {self.technique.tech_id} ({self.machines} máquinas)"


class ProcessPlan(models.Model):
    """Modelo para planes de proceso (rutas de análisis)"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Plan")
    description = models.TextField(verbose_name="Descripción")
    allows_alt_paths = models.BooleanField(default=False, verbose_name="Permite Rutas Alternativas")
    is_active = models.BooleanField(default=True, verbose_name="Activo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    
    class Meta:
        verbose_name = "Plan de Proceso"
        verbose_name_plural = "Planes de Proceso"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class ProcessStep(models.Model):
    """Modelo para pasos dentro de un plan de proceso"""
    plan = models.ForeignKey(ProcessPlan, on_delete=models.CASCADE, verbose_name="Plan de Proceso")
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE, verbose_name="Técnica")
    order = models.IntegerField(verbose_name="Orden")
    optional = models.BooleanField(default=False, verbose_name="Opcional")
    alt_group = models.IntegerField(null=True, blank=True, verbose_name="Grupo Alternativo")
    notes = models.TextField(blank=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Paso de Proceso"
        verbose_name_plural = "Pasos de Proceso"
        unique_together = ['plan', 'order']
        ordering = ['plan', 'order']
    
    def __str__(self):
        return f"{self.plan.name} - Paso {self.order}: {self.technique.tech_id}"


class SampleBatch(models.Model):
    """Modelo para lotes de muestras"""
    RADIOLOGICAL_CLASSES = [
        ('A', 'Clase A'),
        ('B', 'Clase B'),
        ('C', 'Clase C'),
        ('D', 'Clase D'),
    ]
    
    PRIORITY_LEVELS = [
        ('Low', 'Baja'),
        ('Medium', 'Media'),
        ('High', 'Alta'),
        ('Critical', 'Crítica'),
    ]
    
    batch_id = models.CharField(max_length=100, unique=True, verbose_name="ID del Lote")
    process_plan = models.ForeignKey(ProcessPlan, on_delete=models.CASCADE, verbose_name="Plan de Proceso")
    sample_count = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Número de Muestras"
    )
    radiological_class = models.CharField(
        max_length=10, 
        choices=RADIOLOGICAL_CLASSES, 
        verbose_name="Clase Radiológica"
    )
    priority = models.CharField(
        max_length=20, 
        choices=PRIORITY_LEVELS, 
        default='Medium',
        verbose_name="Prioridad"
    )
    due_date = models.DateField(null=True, blank=True, verbose_name="Fecha Objetivo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    is_active = models.BooleanField(default=True, verbose_name="Activo")
    notes = models.TextField(blank=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Lote de Muestras"
        verbose_name_plural = "Lotes de Muestras"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.batch_id} ({self.sample_count} muestras)"


class Changeover(models.Model):
    """Modelo para cambios de configuración entre técnicas"""
    from_technique = models.ForeignKey(
        Technique, 
        on_delete=models.CASCADE, 
        related_name='changeovers_from',
        verbose_name="Técnica Origen"
    )
    to_technique = models.ForeignKey(
        Technique, 
        on_delete=models.CASCADE, 
        related_name='changeovers_to',
        verbose_name="Técnica Destino"
    )
    setup_time_hours = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name="Tiempo de Setup (horas)"
    )
    description = models.TextField(blank=True, verbose_name="Descripción del Cambio")
    
    class Meta:
        verbose_name = "Cambio de Configuración"
        verbose_name_plural = "Cambios de Configuración"
        unique_together = ['from_technique', 'to_technique']
        ordering = ['from_technique', 'to_technique']
    
    def __str__(self):
        return f"{self.from_technique.tech_id} → {self.to_technique.tech_id}"


class Transport(models.Model):
    """Modelo para transporte entre celdas/laboratorios"""
    TRANSPORT_TYPES = [
        ('Internal', 'Interno'),
        ('External', 'Externo'),
        ('Messenger', 'Mensajería'),
        ('Special', 'Especial'),
    ]
    
    from_cell = models.ForeignKey(
        Cell, 
        on_delete=models.CASCADE, 
        related_name='transports_from',
        verbose_name="Celda Origen"
    )
    to_cell = models.ForeignKey(
        Cell, 
        on_delete=models.CASCADE, 
        related_name='transports_to',
        verbose_name="Celda Destino"
    )
    transport_type = models.CharField(
        max_length=20, 
        choices=TRANSPORT_TYPES,
        verbose_name="Tipo de Transporte"
    )
    time_hours = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name="Tiempo de Transporte (horas)"
    )
    available_windows = models.JSONField(
        default=list,
        verbose_name="Ventanas de Disponibilidad"
    )
    risk_penalty = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        verbose_name="Penalización de Riesgo"
    )
    
    class Meta:
        verbose_name = "Transporte"
        verbose_name_plural = "Transportes"
        unique_together = ['from_cell', 'to_cell']
        ordering = ['from_cell', 'to_cell']
    
    def __str__(self):
        return f"{self.from_cell} → {self.to_cell}"


class SchedulingResult(models.Model):
    """Modelo para resultados de programación optimizada"""
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, verbose_name="Escenario")
    weight_set = models.ForeignKey(Weight, on_delete=models.CASCADE, verbose_name="Conjunto de Pesos")
    sample_batches = models.ManyToManyField(SampleBatch, verbose_name="Lotes de Muestras")
    
    # Resultados de programación
    makespan_days = models.FloatField(verbose_name="Makespan (días)")
    total_samples = models.IntegerField(verbose_name="Total de Muestras")
    total_hotcell_hours = models.FloatField(verbose_name="Total Horas Hot Cell")
    avg_utilization = models.FloatField(verbose_name="Utilización Promedio (%)")
    
    # KPIs multiobjetivo
    info_score = models.FloatField(verbose_name="Puntuación de Información")
    risk_score = models.FloatField(verbose_name="Puntuación de Riesgo")
    utility = models.FloatField(verbose_name="Utilidad")
    
    # Metadatos
    solver_time_seconds = models.FloatField(verbose_name="Tiempo de Solución (seg)")
    optimization_mode = models.CharField(
        max_length=20,
        choices=[
            ('supervised', 'Supervisado'),
            ('suggested', 'Sugerido'),
            ('mixed', 'Mixto'),
        ],
        verbose_name="Modo de Optimización"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Cálculo")
    
    class Meta:
        verbose_name = "Resultado de Programación"
        verbose_name_plural = "Resultados de Programación"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.scenario} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class SampleSchedule(models.Model):
    """Modelo para programación detallada de muestras"""
    scheduling_result = models.ForeignKey(
        SchedulingResult, 
        on_delete=models.CASCADE,
        verbose_name="Resultado de Programación"
    )
    sample_batch = models.ForeignKey(SampleBatch, on_delete=models.CASCADE, verbose_name="Lote de Muestras")
    process_step = models.ForeignKey(ProcessStep, on_delete=models.CASCADE, verbose_name="Paso de Proceso")
    assigned_cell = models.ForeignKey(Cell, on_delete=models.CASCADE, verbose_name="Celda Asignada")
    
    # Tiempos de programación
    start_time = models.DateTimeField(verbose_name="Hora de Inicio")
    end_time = models.DateTimeField(verbose_name="Hora de Fin")
    setup_time_hours = models.FloatField(verbose_name="Tiempo de Setup (horas)")
    processing_time_hours = models.FloatField(verbose_name="Tiempo de Procesamiento (horas)")
    
    # Metadatos
    is_completed = models.BooleanField(default=False, verbose_name="Completado")
    notes = models.TextField(blank=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Programación de Muestra"
        verbose_name_plural = "Programaciones de Muestras"
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.sample_batch.batch_id} - {self.process_step.technique.tech_id}"


class CalculationResult(models.Model):
    """Modelo para almacenar resultados de cálculos"""
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, verbose_name="Escenario")
    weight_set = models.ForeignKey(Weight, on_delete=models.CASCADE, verbose_name="Conjunto de Pesos")
    synergy_cap = models.FloatField(verbose_name="Límite de Sinergia")
    
    # Resultados calculados
    makespan_days = models.FloatField(verbose_name="Makespan (días)")
    info_score = models.FloatField(verbose_name="Puntuación de Información")
    risk_score = models.FloatField(verbose_name="Puntuación de Riesgo")
    hotcell_hours = models.FloatField(verbose_name="Horas de Hot Cell")
    utility = models.FloatField(verbose_name="Utilidad")
    
    # Valores normalizados
    info_norm = models.FloatField(verbose_name="Información Normalizada")
    time_norm = models.FloatField(verbose_name="Tiempo Normalizado")
    cell_norm = models.FloatField(verbose_name="Hot Cell Normalizado")
    risk_norm = models.FloatField(verbose_name="Riesgo Normalizado")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Cálculo")
    
    class Meta:
        verbose_name = "Resultado de Cálculo"
        verbose_name_plural = "Resultados de Cálculo"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.scenario} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


# ===== MODELOS PARA EL MOTOR DE TIEMPOS =====

class TimeRoute(models.Model):
    """Modelo para rutas de análisis con cálculo de tiempos"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Ruta")
    description = models.TextField(verbose_name="Descripción")
    is_active = models.BooleanField(default=True, verbose_name="Activa")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    
    class Meta:
        verbose_name = "Ruta de Tiempos"
        verbose_name_plural = "Rutas de Tiempos"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class TimeRouteStep(models.Model):
    """Modelo para pasos en una ruta de tiempos"""
    route = models.ForeignKey(TimeRoute, on_delete=models.CASCADE, verbose_name="Ruta")
    technique_id = models.CharField(max_length=50, verbose_name="ID de Técnica")
    order = models.IntegerField(verbose_name="Orden")
    is_optional = models.BooleanField(default=False, verbose_name="Opcional")
    
    class Meta:
        verbose_name = "Paso de Ruta"
        verbose_name_plural = "Pasos de Ruta"
        unique_together = ['route', 'order']
        ordering = ['route', 'order']
    
    def __str__(self):
        return f"{self.route.name} - Paso {self.order}: {self.technique_id}"


class TimeCalculation(models.Model):
    """Modelo para almacenar cálculos de tiempos"""
    route = models.ForeignKey(TimeRoute, on_delete=models.CASCADE, verbose_name="Ruta")
    n_samples = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Número de Muestras"
    )
    batch_sizes = models.JSONField(
        default=dict,
        verbose_name="Tamaños de Lote por Técnica"
    )
    unattended_fractions = models.JSONField(
        default=dict,
        verbose_name="Fracciones Desatendidas por Técnica"
    )
    
    # Resultados calculados
    total_calendar_hours = models.FloatField(verbose_name="Total Horas Calendario")
    total_hotcell_hours = models.FloatField(verbose_name="Total Horas Hot Cell")
    total_operator_hours = models.FloatField(verbose_name="Total Horas Operador")
    hotcell_fraction = models.FloatField(verbose_name="Fracción Hot Cell")
    operator_fraction = models.FloatField(verbose_name="Fracción Operador")
    estimated_cells_needed = models.FloatField(verbose_name="Celdas Estimadas Necesarias")
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Cálculo")
    calculation_notes = models.TextField(blank=True, verbose_name="Notas del Cálculo")
    
    class Meta:
        verbose_name = "Cálculo de Tiempos"
        verbose_name_plural = "Cálculos de Tiempos"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.route.name} - {self.n_samples} muestras - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class TimeCalculationDetail(models.Model):
    """Modelo para detalles de cálculo por técnica"""
    calculation = models.ForeignKey(TimeCalculation, on_delete=models.CASCADE, verbose_name="Cálculo")
    technique_id = models.CharField(max_length=50, verbose_name="ID de Técnica")
    technique_name = models.CharField(max_length=200, verbose_name="Nombre de Técnica")
    n_batches = models.IntegerField(verbose_name="Número de Lotes")
    calendar_hours = models.FloatField(verbose_name="Horas Calendario")
    hotcell_hours = models.FloatField(verbose_name="Horas Hot Cell")
    operator_hours = models.FloatField(verbose_name="Horas Operador")
    batch_size = models.IntegerField(verbose_name="Tamaño de Lote")
    unattended_fraction = models.FloatField(verbose_name="Fracción Desatendida")
    
    class Meta:
        verbose_name = "Detalle de Cálculo"
        verbose_name_plural = "Detalles de Cálculo"
        ordering = ['calculation', 'technique_id']
    
    def __str__(self):
        return f"{self.calculation} - {self.technique_id}"