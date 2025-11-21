# Proyecto: Tiempo de residencia en celdas calientes

Aplicación Django para estimar los tiempos de proceso de lotes de muestras irradiadas al pasar por celdas calientes, equipos y técnicas de ensayo.

## Puesta en marcha rápida

```bash
# 1) Crear entorno virtual
python -m venv .venv

# 2) Activar (PowerShell)
.\.venv\Scripts\Activate

# 3) Instalar dependencias
pip install -r requirements.txt

# 4) Migraciones iniciales
python manage.py migrate

# 5) Crear superusuario (opcional pero recomendable)
python manage.py createsuperuser

# 6) Arrancar el servidor de desarrollo
python manage.py runserver
```

Accede a `http://127.0.0.1:8000/` para la aplicación y a `http://127.0.0.1:8000/admin/` para el panel de administración.

## Estructura

- `residence_time/`: configuración del proyecto Django.
- `labs/`: aplicación principal con modelos, formularios, vistas, servicios de simulación y URLs.
- `templates/`: plantillas base y de cada vista.
- `static/`: estilos simples (Bootstrap vía CDN + CSS propio).

## Modelos principales

- **Laboratory**: nombre, ubicación, descripción y `num_cells`. Al guardar se crean celdas faltantes automáticamente (politica: no se elimina al reducir el número; primero ajusta las celdas).
- **HotCell**: pertenece a un laboratorio, nivel de blindaje, capacidad y notas.
- **SampleType**: tipos de probeta (código + descripción).
- **Technique**: técnica asociada opcionalmente a un tipo de probeta, con tiempos de setup, test y post-proceso.
- **Equipment**: equipo instalado en una celda, con técnicas que puede ejecutar.
- **TransferPath**: tiempos de traslado entre celdas de un laboratorio.
- **Scenario**: lote de muestras para un laboratorio y tipo de probeta, con número de muestras y retardo de llegada.
- **ScenarioStep**: orden secuencial de técnicas y celdas dentro de un escenario.

Todos los modelos están registrados en el admin para carga rápida de datos.

## Navegación

Menú superior: Dashboard, Laboratorios, Técnicas, Equipos, Escenarios y Simulación.

- **Laboratorios**: listado, alta/edición. Vista de detalle con cuadrícula de celdas y formulario para registrar tiempos de transferencia.
- **Celdas**: detalle/edición accesible desde el laboratorio.
- **Técnicas y Equipos**: CRUD básico.
- **Escenarios**: detalle con pasos ordenados (ScenarioStep) y acceso directo a simulación.
- **Simulación**: selecciona un escenario y calcula tiempos.

## Simulación (simplificada)

Implementada en `labs/services.py::simulate_scenario` bajo estas hipótesis:

1. Cada celda procesa una muestra cada vez (capacidad efectiva = 1).
2. Inicio de cada paso = máx(llegada de la muestra + transferencias, celda libre).
3. Duración del paso = `setup_time + test_time` (y `post_time` si se indicó).
4. Transferencias entre celdas usan `TransferPath`; si no existe, se toma 0 s por defecto.
5. Todas las muestras comparten el mismo `arrival_delay` inicial del escenario.

El resultado incluye tiempo total, estadísticas (mín/med/max) y desglose por muestra y por paso.

## Datos mínimos

1. Crear tipos de probeta (`SampleType`) y, opcionalmente, técnicas asociadas (en admin o vía CRUD de técnicas).
2. Crear laboratorios indicando `num_cells`.
3. Ajustar celdas y definir equipos/técnicas disponibles.
4. Añadir rutas de transferencia entre celdas si procede.
5. Definir escenarios y sus pasos ordenados.
6. Ejecutar la simulación desde el escenario o la pantalla de "Simulación".

## Notas

- Proyecto pensado para SQLite en desarrollo; puedes cambiar a otra base en `residence_time/settings.py`.
- Los tiempos deben indicarse en formato `hh:mm:ss` y no se permiten valores negativos.
