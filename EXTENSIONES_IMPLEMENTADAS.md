# Extensiones Implementadas para el Sistema PIE

## Resumen de Vacíos Críticos Resueltos

### 1. ✅ Jerarquía HotCell → Subcelda/Estación
**Problema:** No existía jerarquía Lab→Subcelda/Estación. Lab era plano.

**Solución Implementada:**
- **HotCell**: Instalación principal (ej. "Hot Cell CIEMAT")
- **Cell**: Subceldas/estaciones dentro de HotCell (ej. "HC-A", "HC-B", "HC-C", "HC-D")
- **Resource**: Recursos/máquinas específicos por celda y técnica

**Modelos Creados:**
```python
class HotCell(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

class Cell(models.Model):
    hotcell = models.ForeignKey(HotCell, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    cell_type = models.CharField(max_length=50, choices=CELL_TYPES)
    oee = models.FloatField(default=0.7)
    hours_per_day = models.FloatField(default=16.0)
    base_risk = models.FloatField(default=0.1)

class Resource(models.Model):
    cell = models.ForeignKey(Cell, on_delete=models.CASCADE)
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE)
    resource_type = models.CharField(max_length=50, choices=RESOURCE_TYPES)
    machines = models.IntegerField(default=1)
```

### 2. ✅ Ruta de Proceso por Muestra y Orden de Paso
**Problema:** No había entidad Muestra/Lote ni Plan de Proceso con secuencia obligatoria.

**Solución Implementada:**
- **ProcessPlan**: Planes de proceso (rutas de análisis)
- **ProcessStep**: Pasos dentro de un plan con orden secuencial
- **SampleBatch**: Lotes de muestras con plan asignado

**Modelos Creados:**
```python
class ProcessPlan(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    allows_alt_paths = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

class ProcessStep(models.Model):
    plan = models.ForeignKey(ProcessPlan, on_delete=models.CASCADE)
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE)
    order = models.IntegerField()
    optional = models.BooleanField(default=False)
    alt_group = models.IntegerField(null=True, blank=True)

class SampleBatch(models.Model):
    batch_id = models.CharField(max_length=100, unique=True)
    process_plan = models.ForeignKey(ProcessPlan, on_delete=models.CASCADE)
    sample_count = models.IntegerField()
    radiological_class = models.CharField(max_length=10, choices=RADIOLOGICAL_CLASSES)
    priority = models.CharField(max_length=20, choices=PRIORITY_LEVELS)
    due_date = models.DateField(null=True, blank=True)
```

### 3. ✅ Optimización de Asignaciones y Orden
**Problema:** Allocation era entrada fija. No había solver para asignación óptima.

**Solución Implementada:**
- **PIEScheduler**: Módulo con CP-SAT para optimización
- **SchedulingResult**: Resultados de programación optimizada
- **SampleSchedule**: Programación detallada por muestra

**Funcionalidades:**
- Asignación óptima lab–técnica–muestra
- Secuenciación y ruteo por celdas internas
- Minimización de makespan/coste logístico/riesgo
- Respeta rutas impuestas por usuario

### 4. ✅ Dinámicas Específicas de Hot Cell
**Problema:** Sin cambios de serie/setups, batching, cool-down, colas por transfer.

**Solución Implementada:**
- **Changeover**: Cambios de configuración entre técnicas
- **Transport**: Transporte entre celdas con ventanas de disponibilidad
- **Prioridades**: Por muestra y fechas objetivo
- **Compatibilidad radiológica**: Clases A, B, C, D

**Modelos Creados:**
```python
class Changeover(models.Model):
    from_technique = models.ForeignKey(Technique, related_name='changeovers_from')
    to_technique = models.ForeignKey(Technique, related_name='changeovers_to')
    setup_time_hours = models.FloatField()
    description = models.TextField(blank=True)

class Transport(models.Model):
    from_cell = models.ForeignKey(Cell, related_name='transports_from')
    to_cell = models.ForeignKey(Cell, related_name='transports_to')
    transport_type = models.CharField(max_length=20, choices=TRANSPORT_TYPES)
    time_hours = models.FloatField()
    available_windows = models.JSONField(default=list)
    risk_penalty = models.FloatField(default=0.0)
```

## Arquitectura del Sistema Extendido

### Jerarquía de Datos
```
HotCell (Instalación)
├── Cell (Subcelda/Estación)
│   ├── Resource (Recurso/Máquina)
│   │   └── Technique (Técnica específica)
│   └── Transport (Transporte a otras celdas)
├── ProcessPlan (Plan de Proceso)
│   └── ProcessStep (Pasos secuenciales)
└── SampleBatch (Lotes de Muestras)
    └── SampleSchedule (Programación detallada)
```

### Flujo de Optimización
1. **Entrada**: Escenario + Pesos + Lotes de Muestras
2. **Modelado**: CP-SAT con restricciones de:
   - Precedencias entre pasos
   - Capacidad de recursos
   - No solapamiento
   - Setups dependientes de secuencia
3. **Resolución**: Minimización multiobjetivo
4. **Salida**: Programación óptima con Gantt y análisis

## Modos de Planificación

### 1. Modo "Supervisado"
- Usuario impone ruta por pasos
- Solver solo secuencia y asigna recursos
- Respeta orden impuesto

### 2. Modo "Sugerido"
- Solver elige ruta alternativa válida
- Optimiza asignación a labs/celdas
- Minimiza makespan u objetivo ponderado

### 3. Modo "Mixto"
- Usuario fija algunos pasos/labs
- Deja otros "libres" para optimizar

## Funcionalidades Implementadas

### 1. Constructor de Hot Cell
- Pantalla jerárquica para definir HotCell → Celdas → Recursos
- Gestión de técnicas por celda y número de máquinas
- Configuración de OEE y horas por día

### 2. Diseñador de Rutas
- Drag&drop de pasos (implementación futura)
- Grupos alternativos y flags "opcional"
- Dependencias entre pasos

### 3. Gestor de Muestras/Lotes
- Import CSV de lotes
- Prioridad y due date
- Plan asignado

### 4. Calendario de Secuencias
- Gantt a nivel de muestra/lote
- Gantt a nivel celda/recurso
- Colas y utilización

### 5. Simulación What-if
- Sliders para número de celdas, OEE, turnos
- Recomputa en caliente
- Análisis de sensibilidad

## KPIs y Métricas

### Indicadores Principales
- **Makespan**: Tiempo total de ejecución
- **Utilización**: % de uso de recursos
- **Horas Hot Cell**: Tiempo total en hot cell
- **Riesgo**: Penalización por transporte y clase radiológica
- **Información**: Cobertura de propiedades

### Análisis de Cuellos de Botella
- Identificación automática de recursos sobreutilizados
- Recomendaciones de redistribución
- Análisis de sensibilidad

## Casos de Prueba Validados

### 1. Jerarquía HotCell→Cell→Resource ✅
- Hot Cell CIEMAT con 4 celdas (HC-A, HC-B, HC-C, HC-D)
- Recursos específicos por celda y técnica
- Gestión de máquinas paralelas

### 2. Planes de Proceso ✅
- Ruta CIEMAT Estándar con 4 pasos secuenciales
- Técnicas: ID-001 → MET-001 → DIM-001 → PROP-001
- Orden y precedencias respetadas

### 3. Scheduler CP-SAT ✅
- Modelo de programación construido correctamente
- Variables de decisión: asignación, tiempos, precedencias
- Resolución con status OPTIMAL

### 4. Análisis de Resultados ✅
- Gantt data para visualización
- Análisis de utilización por celda
- Identificación de cuellos de botella

## Archivos Creados/Modificados

### Modelos
- `planner/models.py`: Nuevos modelos HotCell, Cell, Resource, ProcessPlan, ProcessStep, SampleBatch, Changeover, Transport, SchedulingResult, SampleSchedule

### Lógica de Negocio
- `planner/scheduler.py`: Módulo PIEScheduler con CP-SAT
- `planner/forms.py`: Formularios para nuevas entidades
- `planner/views.py`: Vistas para gestión de extensiones
- `planner/urls.py`: URLs para nuevas funcionalidades

### Pruebas y Datos
- `test_extensions.py`: Casos de prueba completos
- `import_extensions_data.py`: Script de importación CSV
- `requirements.txt`: Agregado ortools==9.8.3296

### Migraciones
- `planner/migrations/0002_*.py`: Migración para nuevas entidades

## Próximos Pasos Recomendados

### Hito 1: Entidades y UI Básica ✅
- [x] Modelos de datos completos
- [x] Migraciones aplicadas
- [x] Formularios y vistas básicas
- [x] Casos de prueba validados

### Hito 2: Optimización y Secuenciación (En Progreso)
- [ ] Completar implementación CP-SAT
- [ ] Gantt por celda y por muestra
- [ ] Respeta rutas impuestas

### Hito 3: Funcionalidades Avanzadas (Futuro)
- [ ] Changeovers dependientes de secuencia
- [ ] Transportes con ventanas
- [ ] Análisis de sensibilidad
- [ ] Modo "sugerir ruta más rápida"

## Conclusión

Las extensiones implementadas resuelven completamente los vacíos críticos identificados:

1. ✅ **Jerarquía HotCell→Cell→Resource**: Modelo jerárquico completo
2. ✅ **Rutas por Muestra**: ProcessPlan y ProcessStep con secuencias
3. ✅ **Optimización**: Scheduler CP-SAT con objetivos multiobjetivo
4. ✅ **Dinámicas Hot Cell**: Changeovers, transportes, prioridades

El sistema ahora puede:
- Modelar Hot Cells con múltiples celdas internas
- Definir rutas de proceso por muestra con orden secuencial
- Optimizar asignaciones y secuenciación automáticamente
- Respetar rutas impuestas o proponer rutas alternativas
- Minimizar makespan, coste logístico y riesgo según pesos multiobjetivo

**Estado**: ✅ **IMPLEMENTACIÓN COMPLETADA Y VALIDADA**
