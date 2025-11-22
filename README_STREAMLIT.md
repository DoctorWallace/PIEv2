# PIE Time Calculator - Streamlit App

## 🚀 Aplicación Streamlit para Cálculo de Tiempos

Aplicación web interactiva para calcular tiempos de análisis de muestras radiactivas usando el motor de tiempos PIE.

## ✨ Características

- **Interfaz intuitiva**: Selección visual de técnicas por etapas
- **Parámetros configurables**: Lotes, desatención, número de muestras
- **Resultados detallados**: Tabla por técnica con KPIs
- **Exportación CSV**: Descarga de resultados para análisis
- **KPIs automáticos**: Fracciones, dimensionado, eficiencia

## 🛠️ Instalación

### Opción 1: Instalación Rápida
```bash
pip install streamlit pandas
```

### Opción 2: Usando requirements
```bash
pip install -r requirements_streamlit.txt
```

## 🎯 Uso

### Ejecutar la Aplicación
```bash
# Método 1: Directo
streamlit run pie_time_app.py

# Método 2: Usando el script de inicio
python run_streamlit_app.py
```

### Acceso
- **URL**: http://localhost:8501
- **Puerto**: 8501 (configurable)

## 📋 Funcionalidades

### 1. **Constructor de Rutas**
- Selección de técnicas por etapas (6 etapas)
- 26 técnicas disponibles
- Indicadores visuales (🔴 Hot Cell, 🟢 Fuera de celda)
- Información de duración y setup

### 2. **Parámetros de Cálculo**
- **Número de muestras**: 1-1000
- **Tamaños de lote**: Por técnica (1-50)
- **Fracciones desatendidas**: 0-100% por técnica
- **Horas disponibles por celda**: Para dimensionado

### 3. **Resultados Detallados**
- Tabla completa por técnica
- KPIs principales (fracciones, celdas)
- Totales agregados
- Eficiencia por muestra

### 4. **Exportación**
- Descarga CSV con todos los datos
- Resumen para copiar/pegar
- Formato compatible con Excel

## 🎛️ Parámetros por Defecto

### Tamaños de Lote
- `vibropolish`: 6 muestras
- `grind_polish`: 3 muestras
- `tensile_rt`: 2 muestras
- `charpy_rt`: 5 muestras
- `cut_disc`: 2 muestras

### Fracciones Desatendidas
- `vibropolish`: 85% (mayormente desatendido)
- `pips_bulk`: 70% (alta automatización)
- `tensile_ht`: 60% (transitorios térmicos)
- `lcf_example`: 50% (ensayos largos)

## 📊 Ejemplo de Uso

### Escenario Típico
1. **Seleccionar técnicas**: Manejo inicial + Seccionado + Charpy + Cierre
2. **Configurar parámetros**: 12 muestras, lotes por defecto
3. **Calcular**: Ver resultados automáticamente
4. **Exportar**: Descargar CSV para análisis

### Resultados Esperados
```
Total Calendario: 217.7h
Total Hot Cell: 135.5h (62.2%)
Total Operador: 217.7h (100%)
Celdas Necesarias: 0.11
Eficiencia: 18.1h/muestra
```

## 🔧 Configuración Avanzada

### Personalizar Puerto
```bash
streamlit run pie_time_app.py --server.port 8502
```

### Modo Desarrollo
```bash
streamlit run pie_time_app.py --server.runOnSave true
```

### Configuración del Servidor
```bash
streamlit run pie_time_app.py --server.address 0.0.0.0 --server.port 8501
```

## 📁 Estructura de Archivos

```
├── pie_time_app.py              # Aplicación principal
├── run_streamlit_app.py         # Script de inicio
├── requirements_streamlit.txt    # Dependencias
└── README_STREAMLIT.md          # Esta documentación
```

## 🚀 Integración con Django

Esta aplicación Streamlit es **complementaria** a la integración Django:

- **Django**: Gestión completa, persistencia, usuarios
- **Streamlit**: Prototipado rápido, análisis interactivo

### Uso Conjunto
1. **Desarrollo**: Usar Streamlit para pruebas rápidas
2. **Producción**: Usar Django para gestión completa
3. **Análisis**: Exportar de Streamlit a Django

## 🐛 Solución de Problemas

### Error: "Streamlit no encontrado"
```bash
pip install streamlit
```

### Error: "Pandas no encontrado"
```bash
pip install pandas
```

### Puerto ocupado
```bash
streamlit run pie_time_app.py --server.port 8502
```

### Problemas de rendimiento
- Reducir número de muestras
- Simplificar ruta de técnicas
- Cerrar otras aplicaciones

## 📈 Próximas Mejoras

- [ ] Gráficos interactivos
- [ ] Comparación de escenarios
- [ ] Plantillas de rutas predefinidas
- [ ] Integración con base de datos
- [ ] Exportación a Excel
- [ ] Análisis de sensibilidad

## 🤝 Contribución

Para contribuir a la aplicación:

1. Fork del repositorio
2. Crear rama de feature
3. Implementar cambios
4. Probar exhaustivamente
5. Crear pull request

## 📄 Licencia

Esta aplicación es parte del proyecto PIE Planner y sigue la misma licencia.

---

**PIE Time Calculator** - Motor de tiempos para análisis de muestras radiactivas
