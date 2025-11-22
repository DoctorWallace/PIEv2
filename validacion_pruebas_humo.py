#!/usr/bin/env python3
"""
Validación de Pruebas de Humo - PIE Time Calculator
Verifica que los cálculos coincidan exactamente con los valores esperados
"""

import sys
import os

# Agregar el directorio actual al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pie_time_app import (
    TECHS, compute_route_times, RunParams,
    kpi_hotcell_fraction, kpi_operator_fraction, estimate_cells_needed
)

def prueba_caso_a():
    """Caso A: recv_docs + charpy_rt, N=12, lotes=1, desatención=0"""
    print("🧪 PRUEBA CASO A: recv_docs + charpy_rt")
    print("=" * 50)
    
    # Ruta simple
    route = ["recv_docs", "charpy_rt"]
    
    # Parámetros: N=12, lotes=1, desatención=0
    params = RunParams(
        n_samples=12,
        batch_size={},  # Todos los lotes = 1 (por defecto)
        unattended_frac={}  # Todas las desatención = 0 (por defecto)
    )
    
    # Calcular
    results = compute_route_times(route, params)
    
    print(f"Ruta: {route}")
    print(f"Muestras: {params.n_samples}")
    print(f"Lotes: todos = 1 (por defecto)")
    print(f"Desatención: todas = 0 (por defecto)")
    print()
    
    # Verificar recv_docs
    recv_docs_result = next(r for r in results.per_task if r.tech_id == "recv_docs")
    recv_docs_expected = 3.25 * 12  # (0.25 + 3.0) * 12 = 39.00
    print(f"recv_docs:")
    print(f"  Esperado: 39.00h calendario, 0.00h hot-cell, 39.00h operador")
    print(f"  Calculado: {recv_docs_result.calendar_hr:.2f}h calendario, {recv_docs_result.hotcell_hr:.2f}h hot-cell, {recv_docs_result.operator_hr:.2f}h operador")
    print(f"  ✅ {'CORRECTO' if abs(recv_docs_result.calendar_hr - 39.00) < 0.01 else '❌ ERROR'}")
    
    # Verificar charpy_rt
    charpy_result = next(r for r in results.per_task if r.tech_id == "charpy_rt")
    charpy_expected = 0.50 * 12  # (0.25 + 0.25) * 12 = 6.00
    print(f"charpy_rt:")
    print(f"  Esperado: 6.00h calendario, 6.00h hot-cell, 6.00h operador")
    print(f"  Calculado: {charpy_result.calendar_hr:.2f}h calendario, {charpy_result.hotcell_hr:.2f}h hot-cell, {charpy_result.operator_hr:.2f}h operador")
    print(f"  ✅ {'CORRECTO' if abs(charpy_result.calendar_hr - 6.00) < 0.01 else '❌ ERROR'}")
    
    # Verificar totales
    print(f"\nTOTALES:")
    print(f"  Esperado: 45.00h calendario, 6.00h hot-cell, 45.00h operador")
    print(f"  Calculado: {results.total_calendar_hr:.2f}h calendario, {results.total_hotcell_hr:.2f}h hot-cell, {results.total_operator_hr:.2f}h operador")
    
    # Verificar fracción hot-cell
    hotcell_frac = kpi_hotcell_fraction(results)
    expected_frac = 6.00 / 45.00  # ≈ 0.133
    print(f"  Fracción hot-cell esperada: {expected_frac:.3f}")
    print(f"  Fracción hot-cell calculada: {hotcell_frac:.3f}")
    print(f"  ✅ {'CORRECTO' if abs(hotcell_frac - expected_frac) < 0.01 else '❌ ERROR'}")
    
    # Validación final
    caso_a_ok = (
        abs(results.total_calendar_hr - 45.00) < 0.01 and
        abs(results.total_hotcell_hr - 6.00) < 0.01 and
        abs(results.total_operator_hr - 45.00) < 0.01 and
        abs(hotcell_frac - expected_frac) < 0.01
    )
    
    print(f"\n🎯 CASO A: {'✅ PASÓ' if caso_a_ok else '❌ FALLÓ'}")
    return caso_a_ok

def prueba_caso_b():
    """Caso B: Solo vibropolish, N=12, lote=6, desatención=0.85"""
    print("\n🧪 PRUEBA CASO B: vibropolish con lotes y desatención")
    print("=" * 50)
    
    # Solo vibropolish
    route = ["vibropolish"]
    
    # Parámetros: N=12, lote=6, desatención=0.85
    params = RunParams(
        n_samples=12,
        batch_size={"vibropolish": 6},
        unattended_frac={"vibropolish": 0.85}
    )
    
    # Calcular
    results = compute_route_times(route, params)
    
    print(f"Ruta: {route}")
    print(f"Muestras: {params.n_samples}")
    print(f"Lote vibropolish: {params.batch_size['vibropolish']}")
    print(f"Desatención vibropolish: {params.unattended_frac['vibropolish']}")
    print()
    
    # Verificar vibropolish
    vibro_result = results.per_task[0]
    cycles_expected = 2  # ceil(12/6) = 2
    calendar_expected = 8.25 * 2  # (0.25 + 8.0) * 2 = 16.50
    hotcell_expected = 16.50  # Es en celda
    operator_expected = (1 - 0.85) * 16.50  # 0.15 * 16.50 = 2.475
    
    print(f"vibropolish:")
    print(f"  Ciclos esperados: {cycles_expected} (ceil(12/6))")
    print(f"  Ciclos calculados: {vibro_result.n_batches}")
    print(f"  ✅ {'CORRECTO' if vibro_result.n_batches == cycles_expected else '❌ ERROR'}")
    
    print(f"  Calendario esperado: {calendar_expected:.2f}h")
    print(f"  Calendario calculado: {vibro_result.calendar_hr:.2f}h")
    print(f"  ✅ {'CORRECTO' if abs(vibro_result.calendar_hr - calendar_expected) < 0.01 else '❌ ERROR'}")
    
    print(f"  Hot-cell esperado: {hotcell_expected:.2f}h")
    print(f"  Hot-cell calculado: {vibro_result.hotcell_hr:.2f}h")
    print(f"  ✅ {'CORRECTO' if abs(vibro_result.hotcell_hr - hotcell_expected) < 0.01 else '❌ ERROR'}")
    
    print(f"  Operador esperado: {operator_expected:.2f}h")
    print(f"  Operador calculado: {vibro_result.operator_hr:.2f}h")
    print(f"  ✅ {'CORRECTO' if abs(vibro_result.operator_hr - operator_expected) < 0.01 else '❌ ERROR'}")
    
    # Verificar celdas necesarias
    cells_needed = estimate_cells_needed(results, 1200.0)
    expected_cells = 16.50 / 1200.0  # ≈ 0.01375
    print(f"\nCeldas necesarias (1200h/año):")
    print(f"  Esperado: {expected_cells:.5f}")
    print(f"  Calculado: {cells_needed:.5f}")
    print(f"  ✅ {'CORRECTO' if abs(cells_needed - expected_cells) < 0.001 else '❌ ERROR'}")
    
    # Validación final
    caso_b_ok = (
        vibro_result.n_batches == cycles_expected and
        abs(vibro_result.calendar_hr - calendar_expected) < 0.01 and
        abs(vibro_result.hotcell_hr - hotcell_expected) < 0.01 and
        abs(vibro_result.operator_hr - operator_expected) < 0.01 and
        abs(cells_needed - expected_cells) < 0.001
    )
    
    print(f"\n🎯 CASO B: {'✅ PASÓ' if caso_b_ok else '❌ FALLÓ'}")
    return caso_b_ok

def validar_tecnicas():
    """Validar que todas las técnicas estén correctamente definidas"""
    print("\n🔍 VALIDACIÓN DE TÉCNICAS")
    print("=" * 50)
    
    print(f"Total de técnicas: {len(TECHS)}")
    
    # Verificar que recv_docs y charpy_rt estén correctos
    recv_docs = TECHS["recv_docs"]
    charpy_rt = TECHS["charpy_rt"]
    vibropolish = TECHS["vibropolish"]
    
    print(f"\nrecv_docs:")
    print(f"  Duración: {recv_docs.duration_hr}h (esperado: 3.0h)")
    print(f"  Setup: {recv_docs.setup_hr}h (esperado: 0.25h)")
    print(f"  Hot-cell: {recv_docs.hotcell} (esperado: 0)")
    print(f"  ✅ {'CORRECTO' if recv_docs.duration_hr == 3.0 and recv_docs.setup_hr == 0.25 and recv_docs.hotcell == 0 else '❌ ERROR'}")
    
    print(f"\ncharpy_rt:")
    print(f"  Duración: {charpy_rt.duration_hr}h (esperado: 0.25h)")
    print(f"  Setup: {charpy_rt.setup_hr}h (esperado: 0.25h)")
    print(f"  Hot-cell: {charpy_rt.hotcell} (esperado: 1)")
    print(f"  ✅ {'CORRECTO' if charpy_rt.duration_hr == 0.25 and charpy_rt.setup_hr == 0.25 and charpy_rt.hotcell == 1 else '❌ ERROR'}")
    
    print(f"\nvibropolish:")
    print(f"  Duración: {vibropolish.duration_hr}h (esperado: 8.0h)")
    print(f"  Setup: {vibropolish.setup_hr}h (esperado: 0.25h)")
    print(f"  Hot-cell: {vibropolish.hotcell} (esperado: 1)")
    print(f"  ✅ {'CORRECTO' if vibropolish.duration_hr == 8.0 and vibropolish.setup_hr == 0.25 and vibropolish.hotcell == 1 else '❌ ERROR'}")

def main():
    """Ejecutar todas las validaciones"""
    print("🚀 VALIDACIÓN DE PRUEBAS DE HUMO - PIE TIME CALCULATOR")
    print("=" * 60)
    
    try:
        # Validar técnicas
        validar_tecnicas()
        
        # Ejecutar pruebas de humo
        caso_a_ok = prueba_caso_a()
        caso_b_ok = prueba_caso_b()
        
        # Resultado final
        print("\n" + "=" * 60)
        print("🎯 RESULTADO FINAL")
        print("=" * 60)
        
        if caso_a_ok and caso_b_ok:
            print("✅ TODAS LAS PRUEBAS PASARON")
            print("✅ Motor de tiempos funcionando correctamente")
            print("✅ Cálculos coinciden exactamente con valores esperados")
            print("\n🚀 La aplicación está lista para usar:")
            print("   python -m streamlit run pie_time_app.py")
        else:
            print("❌ ALGUNAS PRUEBAS FALLARON")
            print("❌ Revisar implementación del motor")
            
    except Exception as e:
        print(f"❌ Error durante la validación: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
