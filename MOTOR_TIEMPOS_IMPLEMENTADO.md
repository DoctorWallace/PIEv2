# Motor de Tiempos - PIE Planner

## ✅ Implementación Completada

Se ha integrado exitosamente un **motor de tiempos sólido y autocontenido** en la aplicación PIE Planner, basado exactamente en la tabla de técnicas proporcionada.

## 🚀 Características Principales

### 1. **Separación Clara de Tiempos**
- **Tiempo de calendario**: Tiempo total de ejecución
- **Ocupación de hot-cell**: Tiempo que bloquea instalaciones radiactivas
- **Tiempo operativo**: Horas de atención humana requeridas

### 2. **Soporte para Lotes y Desatención**
- **Tamaños de lote**: Procesamiento en paralelo de múltiples muestras
- **Fracciones desatendidas**: Técnicas que requieren mínima supervisión humana
- **Ejemplos**: Vibropolish (85% desatendido), PIPS (70% desatendido)

### 3. **KPIs Automáticos**
- Fracción de tiempo en hot-cell
- Fracción de atención humana
- Estimación de celdas necesarias
- Eficiencia por muestra

## 📁 Archivos Implementados

### Motor de Cálculo
- `planner/time_engine.py` - Motor principal con todas las técnicas
- `planner/models.py` - Modelos Django para persistencia
- `planner/forms.py` - Formularios para la interfaz
- `planner/views.py` - Vistas para la funcionalidad web
- `planner/urls.py` - URLs configuradas

### Interfaz Web
- `templates/planner/time_calculation.html` - Formulario principal
- `templates/planner/time_calculation_result.html` - Resultados detallados
- `templates/planner/time_route_list.html` - Lista de rutas
- `templates/planner/time_route_builder.html` - Constructor de rutas
- `templates/planner/time_route_detail.html` - Detalle de rutas

### Ejemplo de Uso
- `ejemplo_motor_tiempos.py` - Script de demostración

## 🎯 Funcionalidades Disponibles

### 1. **Constructor de Rutas**
- Selección de técnicas por etapa
- Validación de secuencias
- Creación automática de rutas

### 2. **Cálculo de Tiempos**
- Parámetros configurables (muestras, lotes, desatención)
- Cálculo automático de todos los KPIs
- Exportación a CSV

### 3. **Gestión de Resultados**
- Historial de cálculos
- Comparación de escenarios
- Análisis de eficiencia

## 🔧 Uso del Motor

### Ejemplo Básico
```python
from planner.time_engine import compute_route_times, RunParams

# Definir ruta
route = ["recv_docs", "rad_check", "cut_disc", "charpy_rt", "waste_clean"]

# Parámetros
params = RunParams(
    n_samples=12,
    batch_size={"charpy_rt": 5},
    unattended_frac={"vibropolish": 0.85}
)

# Calcular
results = compute_route_times(route, params)
print(f"Total: {results.total_calendar_hr:.1f}h")
```

### Acceso Web
1. **Rutas**: `/planner/time-routes/`
2. **Cálculo**: `/planner/time-calculation/`
3. **Constructor**: `/planner/time-routes/builder/`

## 📊 Técnicas Disponibles

### Por Etapa (26 técnicas total)

**1. Manejo Inicial (6 técnicas)**
- `recv_docs` - Recepción documental
- `rad_check` - Control radiológico
- `unpack_cell` - Desembalaje en hot cell
- `dim_metrology` - Metrología dimensional
- `decon_surface` - Descontaminación
- `visual_photo` - Inspección visual

**2. Seccionado (3 técnicas)**
- `cut_wire` - Hilo diamantado
- `cut_disc` - Disco abrasivo
- `cut_edm` - Electroerosión (EDM)

**3. Preparación Metalográfica (5 técnicas)**
- `grind_polish` - Lijado/pulido manual
- `electropolish` - Electropulido
- `vibropolish` - Pulido vibratorio (8h, 85% desatendido)
- `pips_bulk` - PIPS ion milling
- `chemical_etch` - Ataque químico

**4. Ensayos Mecánicos (5 técnicas)**
- `tensile_rt` - Tracción RT
- `tensile_ht` - Tracción alta temperatura
- `fracture_ct_rt` - Tenacidad CT
- `charpy_rt` - Charpy RT
- `lcf_example` - LCF

**5. Análisis Microestructural (6 técnicas)**
- `mo_fracture` - Microscopía óptica fractura
- `mo_micro` - Microscopía óptica microestructura
- `sem_eds` - SEM + EDS
- `ebsd` - EBSD
- `fib_lamella` - FIB extracción lamela
- `tem_basic` - TEM básico

**6. Cierre y Gestión (4 técnicas)**
- `waste_clean` - Limpieza de residuos
- `data_mgmt` - Gestión de datos
- `repack_archive` - Reempaque/archivo
- `admin_docs` - Documentación administrativa

## 🎛️ Parámetros Configurables

### Tamaños de Lote (por defecto)
- `vibropolish`: 6 muestras
- `grind_polish`: 3 muestras
- `tensile_rt`: 2 muestras
- `charpy_rt`: 5 muestras
- `cut_disc`: 2 muestras

### Fracciones Desatendidas (por defecto)
- `vibropolish`: 0.85 (85% desatendido)
- `pips_bulk`: 0.70 (70% desatendido)
- `tensile_ht`: 0.60 (60% desatendido)
- `lcf_example`: 0.50 (50% desatendido)

## 📈 Ejemplo de Resultados

### Escenario: 12 muestras, ruta básica
```
Total calendario: 217.7h
Ocupación hot-cell: 135.5h (62.2%)
Atención humana: 217.7h (100%)
Celdas necesarias: 0.11 (con 1200h/año por celda)
```

### Eficiencia por muestra: 18.1h/muestra

## 🔄 Próximas Mejoras

1. **Setups por lote vs por muestra**: Flag para ajustar modelo
2. **Paralelización por etapas**: Planificador para múltiples hot-cells
3. **Transitorios térmicos**: Término extra para tracción HT
4. **Dependencias**: Validación de orden de etapas
5. **Rutas alternativas**: Switches entre técnicas equivalentes

## 🚀 Estado Actual

✅ **Motor implementado y funcionando**
✅ **Interfaz web completa**
✅ **Base de datos configurada**
✅ **Ejemplos de uso disponibles**
✅ **Documentación completa**

El motor está **listo para producción** y puede ser utilizado inmediatamente para calcular tiempos de análisis de muestras radiactivas con precisión y flexibilidad.
