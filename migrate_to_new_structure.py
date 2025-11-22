#!/usr/bin/env python3
"""
Script para migrar a la nueva estructura Django
Reemplaza los modelos existentes con la nueva arquitectura
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

def backup_existing_models():
    """Hacer backup de los modelos existentes"""
    print("📦 Haciendo backup de modelos existentes...")
    
    # Crear archivos de backup
    backup_files = [
        'planner/models_backup.py',
        'planner/views_backup.py', 
        'planner/urls_backup.py'
    ]
    
    for backup_file in backup_files:
        if os.path.exists(backup_file.replace('_backup', '')):
            os.rename(backup_file.replace('_backup', ''), backup_file)
            print(f"✅ Backup creado: {backup_file}")

def replace_models():
    """Reemplazar los modelos con la nueva estructura"""
    print("🔄 Reemplazando modelos...")
    
    # Reemplazar models.py
    if os.path.exists('planner/models_new.py'):
        os.rename('planner/models.py', 'planner/models_old.py')
        os.rename('planner/models_new.py', 'planner/models.py')
        print("✅ models.py reemplazado")
    
    # Reemplazar views.py
    if os.path.exists('planner/views_new.py'):
        os.rename('planner/views.py', 'planner/views_old.py')
        os.rename('planner/views_new.py', 'planner/views.py')
        print("✅ views.py reemplazado")
    
    # Reemplazar urls.py
    if os.path.exists('planner/urls_new.py'):
        os.rename('planner/urls.py', 'planner/urls_old.py')
        os.rename('planner/urls_new.py', 'planner/urls.py')
        print("✅ urls.py reemplazado")

def create_migrations():
    """Crear migraciones para la nueva estructura"""
    print("📝 Creando migraciones...")
    
    try:
        # Crear migraciones
        call_command('makemigrations', 'planner')
        print("✅ Migraciones creadas")
        
        # Aplicar migraciones
        call_command('migrate', 'planner')
        print("✅ Migraciones aplicadas")
        
    except Exception as e:
        print(f"❌ Error en migraciones: {e}")
        return False
    
    return True

def load_techniques():
    """Cargar las técnicas usando el comando de gestión"""
    print("📚 Cargando técnicas...")
    
    try:
        call_command('load_techs')
        print("✅ Técnicas cargadas")
        return True
    except Exception as e:
        print(f"❌ Error cargando técnicas: {e}")
        return False

def create_sample_data():
    """Crear datos de ejemplo"""
    print("🎯 Creando datos de ejemplo...")
    
    try:
        from planner.models import HotCellConfig, Route, RouteStep, Technique
        
        # Crear configuraciones de celda
        HotCellConfig.objects.get_or_create(
            name="Celda Estándar",
            defaults={'annual_available_hr': 1200.0}
        )
        
        HotCellConfig.objects.get_or_create(
            name="Celda Intensiva", 
            defaults={'annual_available_hr': 2000.0}
        )
        
        HotCellConfig.objects.get_or_create(
            name="Celda Básica",
            defaults={'annual_available_hr': 800.0}
        )
        
        # Crear ruta de ejemplo
        route, created = Route.objects.get_or_create(
            name="Ruta Charpy Básica",
            defaults={}
        )
        
        if created:
            # Agregar pasos a la ruta
            techniques = Technique.objects.filter(tech_id__in=[
                'recv_docs', 'rad_check', 'unpack_cell', 'cut_disc', 
                'charpy_rt', 'waste_clean', 'data_mgmt'
            ])
            
            for i, tech in enumerate(techniques):
                RouteStep.objects.create(
                    route=route,
                    technique=tech,
                    order=i,
                    batch_size=1 if tech.tech_id != 'vibropolish' else 6,
                    unattended_frac=0.0 if tech.tech_id != 'vibropolish' else 0.85
                )
        
        print("✅ Datos de ejemplo creados")
        return True
        
    except Exception as e:
        print(f"❌ Error creando datos de ejemplo: {e}")
        return False

def test_new_structure():
    """Probar que la nueva estructura funciona"""
    print("🧪 Probando nueva estructura...")
    
    try:
        from planner.models import Technique, Route, RouteStep, HotCellConfig
        from planner.services.time_engine import compute_route, estimate_cells_needed
        
        # Probar modelos
        techniques_count = Technique.objects.count()
        routes_count = Route.objects.count()
        cells_count = HotCellConfig.objects.count()
        
        print(f"✅ Técnicas: {techniques_count}")
        print(f"✅ Rutas: {routes_count}")
        print(f"✅ Celdas: {cells_count}")
        
        # Probar motor de tiempos
        if routes_count > 0:
            route = Route.objects.first()
            steps = route.steps.select_related('technique').all()
            rows, totals = compute_route(steps, 10)
            
            print(f"✅ Motor de tiempos funcionando")
            print(f"   Calendario: {totals['calendar_hr']:.1f}h")
            print(f"   Hot-cell: {totals['hotcell_hr']:.1f}h")
            print(f"   Operador: {totals['operator_hr']:.1f}h")
        
        return True
        
    except Exception as e:
        print(f"❌ Error probando estructura: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal de migración"""
    print("🚀 MIGRACIÓN A NUEVA ESTRUCTURA DJANGO")
    print("=" * 50)
    
    try:
        # Paso 1: Backup
        backup_existing_models()
        
        # Paso 2: Reemplazar archivos
        replace_models()
        
        # Paso 3: Crear migraciones
        if not create_migrations():
            print("❌ Falló la migración de base de datos")
            return False
        
        # Paso 4: Cargar técnicas
        if not load_techniques():
            print("❌ Falló la carga de técnicas")
            return False
        
        # Paso 5: Crear datos de ejemplo
        if not create_sample_data():
            print("❌ Falló la creación de datos de ejemplo")
            return False
        
        # Paso 6: Probar estructura
        if not test_new_structure():
            print("❌ Falló la prueba de la nueva estructura")
            return False
        
        print("\n🎉 MIGRACIÓN COMPLETADA EXITOSAMENTE")
        print("=" * 50)
        print("✅ Nueva estructura Django implementada")
        print("✅ Motor de tiempos integrado")
        print("✅ Técnicas cargadas")
        print("✅ Datos de ejemplo creados")
        print("✅ Todo funcionando correctamente")
        
        print("\n🚀 URLs disponibles:")
        print("   - Constructor de rutas: /planner/routes/")
        print("   - Comparación de escenarios: /planner/compare/")
        
        return True
        
    except Exception as e:
        print(f"❌ Error durante la migración: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
