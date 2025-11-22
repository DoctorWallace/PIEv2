#!/usr/bin/env python3
"""
Test de la nueva estructura Django
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from planner.models import Technique, Route, RouteStep, HotCellConfig
from planner.services.time_engine import compute_route

def test_new_structure():
    """Probar la nueva estructura Django"""
    print("🧪 PROBANDO NUEVA ESTRUCTURA DJANGO")
    print("=" * 50)
    
    # Verificar técnicas
    techniques_count = Technique.objects.count()
    print(f"✅ Técnicas cargadas: {techniques_count}")
    
    # Verificar configuraciones de celda
    cells_count = HotCellConfig.objects.count()
    print(f"✅ Configuraciones de celda: {cells_count}")
    
    # Crear ruta de prueba
    route, created = Route.objects.get_or_create(name="Ruta de Prueba")
    print(f"✅ Ruta {'creada' if created else 'existente'}: {route.name}")
    
    # Agregar pasos a la ruta
    test_techniques = ['recv_docs', 'charpy_rt']
    for i, tech_id in enumerate(test_techniques):
        try:
            tech = Technique.objects.get(tech_id=tech_id)
            RouteStep.objects.get_or_create(
                route=route,
                technique=tech,
                defaults={
                    'order': i,
                    'batch_size': 1,
                    'unattended_frac': 0.0
                }
            )
            print(f"✅ Paso agregado: {tech.technique}")
        except Technique.DoesNotExist:
            print(f"❌ Técnica no encontrada: {tech_id}")
    
    # Probar motor de tiempos
    steps = route.steps.select_related('technique').all()
    print(f"✅ Pasos en ruta: {steps.count()}")
    
    try:
        rows, totals = compute_route(steps, 10)
        print(f"✅ Motor de tiempos funcionando")
        print(f"   Calendario: {totals['calendar_hr']:.1f}h")
        print(f"   Hot-cell: {totals['hotcell_hr']:.1f}h")
        print(f"   Operador: {totals['operator_hr']:.1f}h")
        
        # Mostrar detalles por técnica
        print("\n📊 Detalles por técnica:")
        for row in rows:
            print(f"   {row['tech_id']}: {row['calendar_hr']:.1f}h calendario, {row['hotcell_hr']:.1f}h hot-cell")
        
        return True
        
    except Exception as e:
        print(f"❌ Error en motor de tiempos: {e}")
        return False

if __name__ == "__main__":
    success = test_new_structure()
    if success:
        print("\n🎉 NUEVA ESTRUCTURA FUNCIONANDO CORRECTAMENTE")
    else:
        print("\n❌ HAY PROBLEMAS CON LA NUEVA ESTRUCTURA")
