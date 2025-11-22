#!/usr/bin/env python3
"""
Ejemplo de uso del Motor de Tiempos para PIE Planner
====================================================

Este script demuestra cómo usar el motor de tiempos integrado
para calcular tiempos de análisis de muestras radiactivas.
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from planner.time_engine import (
    compute_route_times, RunParams, 
    kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed,
    get_techniques_by_stage, get_default_batch_sizes, get_default_unattended_fractions
)

def ejemplo_basico():
    """Ejemplo básico de cálculo de tiempos"""
    print("=== EJEMPLO BÁSICO DE CÁLCULO DE TIEMPOS ===\n")
    
    # Ruta típica básica: manejo inicial + corte + preparación + Charpy + cierre
    route_basic = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", "decon_surface", "visual_photo",
        "cut_disc", "grind_polish", "chemical_etch", "charpy_rt",
        "waste_clean", "data_mgmt", "repack_archive", "admin_docs"
    ]
    
    # Parámetros: 12 muestras; vibropolish en lotes de 6 y 85% desatendido
    params = RunParams(
        n_samples=12,
        batch_size={"vibropolish": 6, "grind_polish": 3, "charpy_rt": 5},
        unattended_frac={"vibropolish": 0.85, "pips_bulk": 0.70}
    )
    
    # Ejecutar cálculo
    results = compute_route_times(route_basic, params)
    
    print(f"Ruta: {len(route_basic)} técnicas")
    print(f"Muestras: {params.n_samples}")
    print(f"Total calendario [h]: {results.total_calendar_hr:.2f}")
    print(f"Ocupación hot-cell [h]: {results.total_hotcell_hr:.2f}")
    print(f"Atención humana [h]: {results.total_operator_hr:.2f}")
    print(f"Fracción hot-cell: {kpi_hotcell_fraction(results):.3f}")
    print(f"Fracción operador: {kpi_operator_fraction(results):.3f}")
    
    # Dimensionado de celdas: si cada celda aporta 6 h/día * 200 días = 1200 h/año
    cells = estimate_cells_needed(results, avail_hr_per_cell=1200.0)
    print(f"Celdas necesarias (aprox.): {cells:.2f}")
    
    print("\n--- Detalles por Técnica ---")
    for task in results.per_task:
        print(f"{task.tech_id:15} | {task.n_batches:2} lotes | {task.calendar_hr:6.2f}h calendario | {task.hotcell_hr:6.2f}h hot-cell | {task.operator_hr:6.2f}h operador")

def ejemplo_avanzado():
    """Ejemplo avanzado con diferentes escenarios"""
    print("\n\n=== EJEMPLO AVANZADO: COMPARACIÓN DE ESCENARIOS ===\n")
    
    # Ruta completa con todas las técnicas
    route_completa = [
        "recv_docs", "rad_check", "unpack_cell", "dim_metrology", "decon_surface", "visual_photo",
        "cut_wire", "grind_polish", "vibropolish", "pips_bulk", "chemical_etch",
        "tensile_rt", "tensile_ht", "fracture_ct_rt", "charpy_rt", "lcf_example",
        "mo_fracture", "mo_micro", "sem_eds", "ebsd", "fib_lamella", "tem_basic",
        "waste_clean", "data_mgmt", "repack_archive", "admin_docs"
    ]
    
    # Escenarios de comparación
    escenarios = [
        {
            "nombre": "Escenario Conservador",
            "params": RunParams(n_samples=5, batch_size={}, unattended_frac={})
        },
        {
            "nombre": "Escenario Optimizado",
            "params": RunParams(
                n_samples=20,
                batch_size=get_default_batch_sizes(),
                unattended_frac=get_default_unattended_fractions()
            )
        },
        {
            "nombre": "Escenario Industrial",
            "params": RunParams(
                n_samples=100,
                batch_size={"vibropolish": 20, "grind_polish": 10, "charpy_rt": 25, "tensile_rt": 5},
                unattended_frac={"vibropolish": 0.90, "pips_bulk": 0.80, "tensile_ht": 0.70}
            )
        }
    ]
    
    for escenario in escenarios:
        print(f"\n--- {escenario['nombre']} ---")
        results = compute_route_times(route_completa, escenario['params'])
        
        print(f"Muestras: {escenario['params'].n_samples}")
        print(f"Calendario: {results.total_calendar_hr:.1f}h")
        print(f"Hot-cell: {results.total_hotcell_hr:.1f}h ({kpi_hotcell_fraction(results):.1%})")
        print(f"Operador: {results.total_operator_hr:.1f}h ({kpi_operator_fraction(results):.1%})")
        
        # Eficiencia por muestra
        horas_por_muestra = results.total_calendar_hr / escenario['params'].n_samples
        print(f"Eficiencia: {horas_por_muestra:.2f}h/muestra")

def mostrar_tecnicas_disponibles():
    """Mostrar técnicas disponibles por etapa"""
    print("\n\n=== TÉCNICAS DISPONIBLES POR ETAPA ===\n")
    
    stages = get_techniques_by_stage()
    
    for stage_name, techniques in stages.items():
        print(f"\n{stage_name}:")
        for tech in techniques:
            hotcell_indicator = "🔴" if tech.hotcell else "🟢"
            print(f"  {hotcell_indicator} {tech.tech_id:15} | {tech.technique:30} | {tech.duration_hr:4.1f}h + {tech.setup_hr:4.2f}h setup")

def main():
    """Función principal"""
    print("MOTOR DE TIEMPOS - PIE PLANNER")
    print("=" * 50)
    
    try:
        # Ejecutar ejemplos
        ejemplo_basico()
        ejemplo_avanzado()
        mostrar_tecnicas_disponibles()
        
        print("\n\n=== RESUMEN ===")
        print("✅ Motor de tiempos funcionando correctamente")
        print("✅ Cálculos de calendario, hot-cell y operador")
        print("✅ Soporte para lotes y técnicas desatendidas")
        print("✅ KPIs de eficiencia y dimensionado")
        print("\n🚀 ¡Listo para integrar en la aplicación web!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
