# PIE Planner - Planificador Multiobjetivo

Una aplicación web moderna desarrollada con Django para la planificación multiobjetivo de análisis de materiales en laboratorios.

## Modelo de datos PIE 2025

La nueva capa de dominio describe laboratorios, hot cells, workflows y escenarios mediante `dataclasses` serializables:

- `app/domain/models.py`: entidades `Laboratorio`, `HotCell`, `Workflow`, `Muestra`, `Lote`, `Escenario` y enums (`TechniqueType`, `HotCellType`).
- `app/catalog/durations.py`: catálogo Tabla 14 + encuesta (`get_default_technique_duration`, `get_default_operation_duration`).
- `app/persistence/io.py`: funciones `save_*`/`load_*` con validación Pydantic para JSON/YAML.
- `app/engine/assign.py`: heurística LPT con penalizaciones de burocracia/conectividad y hook OR-Tools.
- `app/engine/sim.py`: simulador SimPy `simulate(...)` que devuelve KPIs, Gantt y top-3 cuellos.
- `app/ui/labs_editor.py` / `app/ui/workflows_editor.py`: wizard en 4 pasos y constructor ordenable de workflows.
- `app/ui/results.py`: agregación de resultados (`build_results_panel`, `clone_scenario_with_updates`).

### Flujo recomendado

1. Definir laboratorio con `LabsEditorWizard` → guardar con `save_lab_json`.
2. Crear workflow usando `WorkflowEditor` → persistir.
3. Configurar escenario y reglas (`Escenario`).
4. Ejecutar asignación (`assign_samples`) respetando tandas/penalizaciones.
5. Simular (`simulate`) para obtener makespan, utilización y esperas.
6. Visualizar KPIs/Gantt con `build_results_panel` y clonar escenarios para estudios *what-if*.

### Tests

```
python -m unittest tests/test_planning_models.py
```

Se cubren: (1) efecto de duplicar capacidad, (2) penalización con/sin esclusa, (3) cálculo de tandas por límite de envío.


## 🚀 Características

- **Interfaz Web Moderna**: Interfaz intuitiva con Bootstrap 5 y gráficos interactivos
- **Gestión Completa de Datos**: CRUD para técnicas, laboratorios, escenarios y asignaciones
- **Cálculos Multiobjetivo**: Optimización considerando información, tiempo, hot cell y riesgo
- **Visualizaciones**: Gráficos interactivos con Chart.js y Plotly
- **Dashboard Intuitivo**: Resumen de KPIs y acceso rápido a funciones
- **Importación/Exportación**: Compatibilidad con archivos CSV existentes

## 📋 Requisitos

- Python 3.8+
- Django 4.2+
- Pandas, NumPy, Matplotlib
- Navegador web moderno

## 🛠️ Instalación

### 1. Clonar o descargar el proyecto

```bash
# Si tienes git
git clone <url-del-repositorio>
cd PIE_multiobjective_app

# O simplemente descargar y extraer el ZIP
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# En Windows
venv\Scripts\activate

# En Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Inicio Rápido

**En Windows:**
```bash
start.bat
```

**En Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**O manualmente:**
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

### 5. Importar datos existentes (opcional)

Si tienes archivos CSV en la carpeta `data/`, puedes importarlos:

```bash
python import_csv_data.py
```

### 6. Acceso a la aplicación

- **Aplicación**: http://127.0.0.1:8000/
- **Admin**: http://127.0.0.1:8000/admin/
- **Usuario**: admin
- **Contraseña**: admin123

## 📖 Uso

### Dashboard Principal

- **KPIs**: Resumen de técnicas, laboratorios, escenarios y cálculos
- **Escenarios Activos**: Lista de escenarios configurados
- **Cálculos Recientes**: Historial de resultados
- **Acciones Rápidas**: Acceso directo a funciones principales

### Gestión de Datos

#### 1. Técnicas
- Definir técnicas de análisis con duración, setup y categoría
- Especificar si requieren hot cell
- Organizar por etapas del proceso

#### 2. Laboratorios
- Configurar laboratorios y celdas
- Establecer horas de operación y OEE
- Definir tipología y riesgo base

#### 3. Escenarios
- Crear escenarios de planificación
- Configurar tiempos de envío entre etapas
- Establecer riesgos base

#### 4. Asignaciones
- Asignar muestras por laboratorio, técnica y escenario
- Gestionar distribución de trabajo

### Cálculos Multiobjetivo

#### Parámetros de Cálculo
- **Escenario**: Seleccionar escenario a analizar
- **Pesos**: Conjunto de pesos para objetivos
- **Sinergia**: Límite de beneficio por sinergias

#### Objetivos Evaluados
1. **Información**: Cobertura de propiedades a analizar
2. **Tiempo**: Makespan total del proceso
3. **Hot Cell**: Carga radiológica total
4. **Riesgo**: Complejidad logística y riesgos

#### Resultados
- **KPIs Principales**: Makespan, información, hot cell, utilidad
- **Timeline**: Cronograma detallado por etapas
- **Cuellos de Botella**: Análisis de limitaciones
- **Gráficos**: Visualizaciones interactivas

## 🎯 Funcionalidades Principales

### 1. Gestión de Técnicas
- CRUD completo para técnicas de análisis
- Categorización por tipo (Mecánico, Microestructural, etc.)
- Organización por etapas del proceso
- Configuración de tiempos y requisitos

### 2. Gestión de Laboratorios
- Configuración de laboratorios y celdas
- Tipologías especializadas (HotCell, Óptica, SEM/FIB, etc.)
- Parámetros de eficiencia (OEE, horas productivas)
- Gestión de riesgo

### 3. Planificación de Escenarios
- Creación de escenarios de análisis
- Configuración de logística entre laboratorios
- Gestión de tiempos de envío y documentación
- Evaluación de riesgos

### 4. Cálculos Avanzados
- Algoritmo de programación multiobjetivo
- Consideración de sinergias entre técnicas
- Análisis de cuellos de botella
- Optimización de recursos

### 5. Visualizaciones
- Gráficos de objetivos normalizados
- Distribución de pesos
- Timeline interactivo
- Análisis de utilización

## 📊 Estructura de Datos

### Modelos Principales
- **Technique**: Técnicas de análisis
- **Lab**: Laboratorios y celdas
- **Scenario**: Escenarios de planificación
- **Allocation**: Asignaciones de muestras
- **Property**: Propiedades a analizar
- **Coverage**: Cobertura de propiedades por técnica
- **Synergy**: Sinergias entre técnicas
- **Logistics**: Logística entre laboratorios
- **Weight**: Conjuntos de pesos para objetivos
- **CalculationResult**: Resultados de cálculos

## 🔧 Configuración Avanzada

### Personalización de Pesos
Los pesos de objetivos se pueden configurar para diferentes estrategias:
- **Equilibrado**: Todos los objetivos con igual peso
- **Tiempo-crítico**: Priorizar reducción de makespan
- **Información-crítico**: Maximizar cobertura de propiedades
- **Riesgo-crítico**: Minimizar exposición radiológica

### Gestión de Sinergias
- Definir sinergias entre técnicas co-localizadas
- Establecer límites máximos de beneficio
- Considerar efectos de proximidad en laboratorios

## 🚨 Solución de Problemas

### Error de Base de Datos
```bash
python manage.py makemigrations
python manage.py migrate
```

### Error de Dependencias
```bash
pip install -r requirements.txt
```

### Error de Importación CSV
Verificar que los archivos CSV estén en la carpeta `data/` con el formato correcto.

### Error de Permisos
En Windows, ejecutar como administrador si hay problemas de permisos.

## 📝 Notas de Desarrollo

### Tecnologías Utilizadas
- **Backend**: Django 4.2, Python 3.8+
- **Frontend**: Bootstrap 5, Chart.js, Plotly.js
- **Base de Datos**: SQLite (desarrollo), PostgreSQL (producción)
- **Cálculos**: Pandas, NumPy, Matplotlib

### Estructura del Proyecto
```
PIE_multiobjective_app/
├── pie_planner/          # Configuración Django
├── planner/              # Aplicación principal
├── templates/            # Templates HTML
├── data/                 # Archivos CSV
├── static/               # Archivos estáticos
├── requirements.txt      # Dependencias
├── manage.py            # Script de gestión
└── README.md            # Este archivo
```

## 🤝 Contribuciones

Para contribuir al proyecto:
1. Fork del repositorio
2. Crear rama de feature
3. Realizar cambios
4. Enviar pull request

## 📄 Licencia

Este proyecto está bajo la licencia MIT. Ver archivo LICENSE para más detalles.

## 📞 Soporte

Para soporte técnico o preguntas:
- Crear issue en el repositorio
- Contactar al equipo de desarrollo
- Revisar documentación técnica

---

**PIE Planner v2.0** - Planificador Multiobjetivo para Análisis de Materiales


