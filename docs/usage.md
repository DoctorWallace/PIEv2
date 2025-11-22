## Guía rápida de conceptos (PIE Planner)

### Laboratories
- Definen la instalación física: nombre, tipo, horas de trabajo, días de burocracia y contadores por tipo radiológico (`hot_cells_count`, `medium_hot_cells_count`, `cold_cells_count`).
- Al guardar, se sincronizan las `WorkCell` físicas para que existan tantas celdas como indiquen los contadores. No se borran celdas sobrantes automáticamente (política conservadora).
- Cada `WorkCell` tiene: `radiation_level` (HOT/MEDIUM/COLD), capacidad, posición (`pos_x`, `pos_y` en la rejilla del layout) y técnicas asociadas (ManyToMany a `Technique`), más un campo libre `other_techniques` para usos no catalogados.
- El layout editable (Laboratories → “Editar layout”) muestra las celdas como cuadrados de colores. Se pueden arrastrar dentro de la rejilla; al soltar se actualizan las coordenadas y se guardan al enviar el formulario.

### Allocations (ruta interna de un laboratorio)
- Representan el flujo que sigue una muestra dentro de un laboratorio concreto.
- Para cada tipo de muestra se define una secuencia ordenada de pasos: celda (`WorkCell`), técnica aplicada y tiempos de setup/ejecución (o referencias a los de `Technique`). Esta secuencia se usará cuando un escenario envíe muestras a ese laboratorio.
- Pendiente de UI de edición: selección de laboratorio + tipo de muestra, lista ordenable de pasos (subir/bajar), y opción de marcar el último paso como almacenamiento.

### Scenarios (plan multi‑laboratorio desde DONES)
- Describen el envío de muestras desde DONES (Escúzar) a uno o varios laboratorios.
- Datos recomendados: nombre/descr., labs participantes (M2M), distribución de muestras por tipo y por lab, coordenadas aproximadas de cada lab para situarlos en el mapa.
- Distancias/tiempos de viaje: se pueden modelar con enlaces `TravelLink` origen→destino con km u horas de transporte (añadir un modelo ligero si se necesitan rutas DONES↔lab o lab↔lab).
- Vista deseada: mapa estático de Europa con marcadores para DONES y labs, y líneas para las rutas (idas/vueltas). No requiere librerías pesadas: basta una imagen de fondo y coordenadas relativas.

### Flujo de trabajo sugerido
1) Crear/editar laboratorios: ajustar contadores de celdas, técnicas por celda, layout (drag&drop).
2) Definir allocations internos por laboratorio y tipo de muestra (secuencia de pasos).
3) Crear escenarios: número de muestras por tipo, labs implicados, reparto de muestras, distancias/rutas.
4) Visualizar: layout de labs, rutas internas (allocations) y mapa de escenario con conexiones desde DONES.

### Notas de solapamientos detectados
- Layout/estaciones: existen `WorkCell` (celdas físicas por tipo radiológico) y `StationLayout`/`StationConnection` (estaciones para el planificador FCFS). `WorkCell` es la capa canónica para el layout de laboratorio; `StationLayout` queda como soporte para el planificador (agregación por técnica).
- Adaptadores de lab: lógica similar en `app/engine/adapters.lab_from_django` y `planner/api._lab_nodes_for_lab`. Conservar la versión de `app/engine/adapters` como canónica para el motor; la API puede funcionar como wrapper.
- Modelos legacy: `LabHotCell` y `LabUnit` coexisten con `WorkCell`. Para el layout y asignación de técnicas físicas, usar `WorkCell`; los modelos legacy se mantienen por compatibilidad.

### Ejemplos de uso
- Escenario simple: 10 muestras de tracción desde DONES a un único lab. Definir lab con celdas HOT/MED/COLD según necesidad, ruta interna en allocations: Preparación → Tracción → Almacenamiento. Crear escenario con 10 muestras de tracción asignadas a ese lab.
- Escenario multi-lab: 20 muestras (10 tracción, 10 fatiga) repartidas entre Lab A (tracción + metalografía) y Lab B (fatiga + almacenamiento). Definir allocations en cada lab según la secuencia interna. En el escenario, asignar 10 muestras de tracción a Lab A y 10 de fatiga a Lab B, añadiendo distancias DONES→A y DONES→B.
