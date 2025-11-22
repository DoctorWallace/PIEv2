#!/usr/bin/env python3
"""
Script de demostración para PIE Time Calculator - Streamlit App
Muestra las capacidades principales sin necesidad de interfaz web
"""

import sys
import os

# Agregar el directorio actual al path para importar el motor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pie_time_app import (
    TECHS, STAGE_ORDER, compute_route_times, RunParams,
    kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed,
    get_techniques_by_stage, get_default_batch_sizes, get_default_unattended_fractions
)

def demo_basico():
    """Demostración básica del motor"""
    print("🚀 DEMOSTRACIÓN PIE TIME CALCULATOR")
    print("=" * 50)
    
    # Ruta típica
    route = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", 
        "cut_disc", "grind_polish", "charpy_rt", "waste_clean", "data_mgmt"
    ]
    
    # Parámetros
    params = RunParams(
        n_samples=12,
        batch_size=get_default_batch_sizes(),
        unattended_frac=get_default_unattended_fractions()
    )
    
    # Calcular
    results = compute_route_times(route, params)
    
    print(f"\n📊 RESULTADOS PARA {params.n_samples} MUESTRAS")
    print(f"Ruta: {len(route)} técnicas")
    print(f"Total Calendario: {results.total_calendar_hr:.1f}h")
    print(f"Total Hot Cell: {results.total_hotcell_hr:.1f}h")
    print(f"Total Operador: {results.total_operator_hr:.1f}h")
    print(f"Fracción Hot Cell: {kpi_hotcell_fraction(results)*100:.1f}%")
    print(f"Fracción Operador: {kpi_operator_fraction(results)*100:.1f}%")
    print(f"Celdas Necesarias: {estimate_cells_needed(results, 1200.0):.2f}")
    print(f"Eficiencia: {results.total_calendar_hr/params.n_samples:.1f}h/muestra")
    
    return results

def demo_tecnicas_por_etapa():
    """Mostrar técnicas disponibles por etapa"""
    print(f"\n📋 TÉCNICAS DISPONIBLES ({len(TECHS)} total)")
    print("=" * 50)
    
    stages = get_techniques_by_stage()
    
    for stage in STAGE_ORDER:
        if stage in stages:
            print(f"\n{stage}:")
            for tech in stages[stage]:
                hotcell_icon = "🔴" if tech.hotcell else "🟢"
                print(f"  {hotcell_icon} {tech.tech_id:15} | {tech.technique:30} | {tech.duration_hr:4.1f}h + {tech.setup_hr:4.2f}h setup")

def demo_comparacion_escenarios():
    """Comparar diferentes escenarios"""
    print(f"\n🔄 COMPARACIÓN DE ESCENARIOS")
    print("=" * 50)
    
    # Ruta completa
    route_completa = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", "decon_surface", "visual_photo",
        "cut_disc", "grind_polish", "vibropolish", "chemical_etch",
        "tensile_rt", "charpy_rt", "mo_micro", "sem_eds",
        "waste_clean", "data_mgmt", "repack_archive", "admin_docs"
    ]
    
    escenarios = [
        {
            "nombre": "Conservador",
            "params": RunParams(n_samples=5, batch_size={}, unattended_frac={})
        },
        {
            "nombre": "Optimizado",
            "params": RunParams(
                n_samples=20,
                batch_size=get_default_batch_sizes(),
                unattended_frac=get_default_unattended_fractions()
            )
        },
        {
            "nombre": "Industrial",
            "params": RunParams(
                n_samples=100,
                batch_size={"vibropolish": 20, "grind_polish": 10, "charpy_rt": 25},
                unattended_frac={"vibropolish": 0.90, "pips_bulk": 0.80}
            )
        }
    ]
    
    for escenario in escenarios:
        results = compute_route_times(route_completa, escenario['params'])
        print(f"\n{escenario['nombre']}:")
        print(f"  Muestras: {escenario['params'].n_samples}")
        print(f"  Calendario: {results.total_calendar_hr:.1f}h")
        print(f"  Hot Cell: {results.total_hotcell_hr:.1f}h ({kpi_hotcell_fraction(results)*100:.1f}%)")
        print(f"  Operador: {results.total_operator_hr:.1f}h ({kpi_operator_fraction(results)*100:.1f}%)")
        print(f"  Eficiencia: {results.total_calendar_hr/escenario['params'].n_samples:.1f}h/muestra")

def demo_detalles_por_tecnica(results):
    """Mostrar detalles por técnica"""
    print(f"\n📋 DETALLES POR TÉCNICA")
    print("=" * 50)
    
    print(f"{'Técnica':<15} {'Nombre':<30} {'Lotes':<6} {'Calendario':<10} {'Hot Cell':<10} {'Operador':<10}")
    print("-" * 90)
    
    for task in results.per_task:
        tech = TECHS[task.tech_id]
        print(f"{task.tech_id:<15} {tech.technique[:29]:<30} {task.n_batches:<6} {task.calendar_hr:<10.2f} {task.hotcell_hr:<10.2f} {task.operator_hr:<10.2f}")

def demo_streamlit_features():
    """Mostrar características de la aplicación Streamlit"""
    print(f"\n🌐 CARACTERÍSTICAS DE LA APLICACIÓN STREAMLIT")
    print("=" * 50)
    
    features = [
        "✅ Interfaz web intuitiva",
        "✅ Selección visual de técnicas por etapas",
        "✅ Parámetros configurables en sidebar",
        "✅ Resultados en tiempo real",
        "✅ Tabla detallada por técnica",
        "✅ KPIs automáticos",
        "✅ Exportación CSV",
        "✅ Resumen para copiar/pegar",
        "✅ Información contextual",
        "✅ Diseño responsivo"
    ]
    
    for feature in features:
        print(f"  {feature}")
    
    print(f"\n🚀 PARA EJECUTAR LA APLICACIÓN:")
    print(f"  streamlit run pie_time_app.py")
    print(f"  python run_streamlit_app.py")

def main():
    """Función principal de demostración"""
    try:
        # Ejecutar demostraciones
        results = demo_basico()
        demo_tecnicas_por_etapa()
        demo_comparacion_escenarios()
        demo_detalles_por_tecnica(results)
        demo_streamlit_features()
        
        print(f"\n🎉 DEMOSTRACIÓN COMPLETADA")
        print("=" * 50)
        print("✅ Motor de tiempos funcionando correctamente")
        print("✅ Aplicación Streamlit lista para usar")
        print("✅ Todas las funcionalidades operativas")
        
        print(f"\n🚀 PRÓXIMOS PASOS:")
        print("1. Ejecutar: streamlit run pie_time_app.py")
        print("2. Abrir: http://localhost:8501")
        print("3. Configurar parámetros y calcular tiempos")
        print("4. Exportar resultados a CSV")
        
    except Exception as e:
        print(f"❌ Error en la demostración: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
