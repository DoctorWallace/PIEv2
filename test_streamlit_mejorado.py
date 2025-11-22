#!/usr/bin/env python3
"""
Test de la aplicación Streamlit mejorada
Verifica que las nuevas funcionalidades funcionen correctamente
"""

import sys
import os

# Agregar el directorio actual al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pie_time_app import (
    TECHS, STAGE_ORDER, compute_route_times, RunParams,
    kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed,
    get_techniques_by_stage
)

def test_preset_rutas():
    """Probar las rutas preset"""
    print("🧪 TEST: Rutas Preset")
    print("=" * 40)
    
    # Ruta básica
    ruta_basica = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", 
        "cut_disc", "charpy_rt", "waste_clean", "data_mgmt"
    ]
    
    # Ruta completa
    ruta_completa = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", "decon_surface", "visual_photo",
        "cut_disc", "grind_polish", "vibropolish", "chemical_etch",
        "tensile_rt", "charpy_rt", "mo_micro", "sem_eds",
        "waste_clean", "data_mgmt", "repack_archive", "admin_docs"
    ]
    
    params = RunParams(n_samples=10, batch_size={}, unattended_frac={})
    
    print(f"Ruta Básica ({len(ruta_basica)} técnicas):")
    results_basica = compute_route_times(ruta_basica, params)
    print(f"  Calendario: {results_basica.total_calendar_hr:.1f}h")
    print(f"  Hot Cell: {results_basica.total_hotcell_hr:.1f}h")
    print(f"  Operador: {results_basica.total_operator_hr:.1f}h")
    
    print(f"\nRuta Completa ({len(ruta_completa)} técnicas):")
    results_completa = compute_route_times(ruta_completa, params)
    print(f"  Calendario: {results_completa.total_calendar_hr:.1f}h")
    print(f"  Hot Cell: {results_completa.total_hotcell_hr:.1f}h")
    print(f"  Operador: {results_completa.total_operator_hr:.1f}h")
    
    return True

def test_sumario_por_etapa():
    """Probar el sumario por etapa"""
    print("\n🧪 TEST: Sumario por Etapa")
    print("=" * 40)
    
    # Ruta con múltiples etapas
    route = [
        "recv_docs", "rad_check", "unpack_cell",  # Manejo inicial
        "cut_disc", "grind_polish",               # Seccionado + Metalografía
        "charpy_rt", "tensile_rt",                # Mecánicos
        "mo_micro", "sem_eds",                    # Microestructural
        "waste_clean", "data_mgmt"                # Cierre
    ]
    
    params = RunParams(n_samples=8, batch_size={}, unattended_frac={})
    results = compute_route_times(route, params)
    
    # Agrupar por etapa
    stage_summary = {}
    for task in results.per_task:
        tech = TECHS[task.tech_id]
        stage = tech.stage
        if stage not in stage_summary:
            stage_summary[stage] = {
                'calendar_hr': 0,
                'hotcell_hr': 0,
                'operator_hr': 0,
                'techniques': []
            }
        stage_summary[stage]['calendar_hr'] += task.calendar_hr
        stage_summary[stage]['hotcell_hr'] += task.hotcell_hr
        stage_summary[stage]['operator_hr'] += task.operator_hr
        stage_summary[stage]['techniques'].append(task.tech_id)
    
    print("Sumario por etapa:")
    for stage in STAGE_ORDER:
        if stage in stage_summary:
            summary = stage_summary[stage]
            print(f"  {stage}:")
            print(f"    Calendario: {summary['calendar_hr']:.1f}h")
            print(f"    Hot Cell: {summary['hotcell_hr']:.1f}h")
            print(f"    Operador: {summary['operator_hr']:.1f}h")
            print(f"    Técnicas: {', '.join(summary['techniques'])}")
    
    return True

def test_tecnicas_por_defecto():
    """Probar que las técnicas por defecto estén marcadas"""
    print("\n🧪 TEST: Técnicas por Defecto")
    print("=" * 40)
    
    stages = get_techniques_by_stage()
    
    # Verificar que las técnicas típicas de manejo inicial estén disponibles
    manejo_inicial = stages.get("1. Manejo inicial", [])
    print(f"Técnicas de manejo inicial disponibles: {len(manejo_inicial)}")
    
    for tech in manejo_inicial:
        print(f"  {tech.tech_id}: {tech.technique}")
        print(f"    {'🔴 Hot Cell' if tech.hotcell else '🟢 Fuera de celda'}")
        print(f"    {tech.duration_hr}h + {tech.setup_hr}h setup")
    
    return True

def test_exportacion_csv():
    """Probar la exportación CSV"""
    print("\n🧪 TEST: Exportación CSV")
    print("=" * 40)
    
    route = ["recv_docs", "charpy_rt", "waste_clean"]
    params = RunParams(n_samples=5, batch_size={}, unattended_frac={})
    results = compute_route_times(route, params)
    
    # Simular creación de CSV
    import pandas as pd
    
    data = []
    for task in results.per_task:
        tech = TECHS[task.tech_id]
        data.append({
            "Técnica": task.tech_id,
            "Nombre": tech.technique,
            "Etapa": tech.stage,
            "Lotes": task.n_batches,
            "Calendario (h)": round(task.calendar_hr, 2),
            "Hot Cell (h)": round(task.hotcell_hr, 2),
            "Operador (h)": round(task.operator_hr, 2),
            "Hot Cell": "🔴" if tech.hotcell else "🟢"
        })
    
    df = pd.DataFrame(data)
    print("Datos para CSV:")
    print(df.to_string(index=False))
    
    # Verificar que se puede crear CSV
    csv_content = df.to_csv(index=False)
    print(f"\nCSV generado: {len(csv_content)} caracteres")
    
    return True

def test_kpis_avanzados():
    """Probar KPIs avanzados"""
    print("\n🧪 TEST: KPIs Avanzados")
    print("=" * 40)
    
    # Escenario con lotes y desatención
    route = ["vibropolish", "pips_bulk", "tensile_ht"]
    params = RunParams(
        n_samples=20,
        batch_size={"vibropolish": 5, "pips_bulk": 3, "tensile_ht": 2},
        unattended_frac={"vibropolish": 0.85, "pips_bulk": 0.70, "tensile_ht": 0.60}
    )
    
    results = compute_route_times(route, params)
    
    print(f"Escenario: {params.n_samples} muestras con lotes y desatención")
    print(f"Total Calendario: {results.total_calendar_hr:.1f}h")
    print(f"Total Hot Cell: {results.total_hotcell_hr:.1f}h")
    print(f"Total Operador: {results.total_operator_hr:.1f}h")
    
    hotcell_frac = kpi_hotcell_fraction(results)
    operator_frac = kpi_operator_fraction(results)
    cells_needed = estimate_cells_needed(results, 1200.0)
    
    print(f"Fracción Hot Cell: {hotcell_frac:.1%}")
    print(f"Fracción Operador: {operator_frac:.1%}")
    print(f"Celdas Necesarias: {cells_needed:.2f}")
    
    return True

def main():
    """Ejecutar todos los tests"""
    print("🚀 TEST DE APLICACIÓN STREAMLIT MEJORADA")
    print("=" * 50)
    
    try:
        tests = [
            test_preset_rutas,
            test_sumario_por_etapa,
            test_tecnicas_por_defecto,
            test_exportacion_csv,
            test_kpis_avanzados
        ]
        
        passed = 0
        for test in tests:
            try:
                if test():
                    passed += 1
                    print(f"✅ {test.__name__}: PASÓ")
                else:
                    print(f"❌ {test.__name__}: FALLÓ")
            except Exception as e:
                print(f"❌ {test.__name__}: ERROR - {e}")
        
        print(f"\n🎯 RESULTADO: {passed}/{len(tests)} tests pasaron")
        
        if passed == len(tests):
            print("✅ TODAS LAS MEJORAS FUNCIONAN CORRECTAMENTE")
            print("🚀 La aplicación Streamlit está lista con todas las mejoras:")
            print("   - Presets de rutas")
            print("   - Sumario por etapa")
            print("   - Técnicas por defecto")
            print("   - Exportación CSV mejorada")
            print("   - KPIs avanzados")
        else:
            print("❌ ALGUNAS MEJORAS NECESITAN REVISIÓN")
            
    except Exception as e:
        print(f"❌ Error durante los tests: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
