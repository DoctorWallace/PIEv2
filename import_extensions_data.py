"""
Script para importar datos de las extensiones desde CSV
"""
import os
import sys
import django
import pandas as pd
from datetime import datetime, timedelta

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from planner.models import *


def import_hotcells_from_csv(file_path):
    """Importar Hot Cells desde CSV"""
    print("Importando Hot Cells...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        hotcell, created = HotCell.objects.get_or_create(
            name=row['name'],
            defaults={
                'description': row.get('description', ''),
                'location': row.get('location', ''),
                'is_active': row.get('is_active', True)
            }
        )
        if created:
            print(f"  ✓ Hot Cell creada: {hotcell}")
        else:
            print(f"  - Hot Cell ya existe: {hotcell}")


def import_cells_from_csv(file_path):
    """Importar Celdas desde CSV"""
    print("Importando Celdas...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        try:
            hotcell = HotCell.objects.get(name=row['hotcell_name'])
            
            cell, created = Cell.objects.get_or_create(
                hotcell=hotcell,
                name=row['name'],
                defaults={
                    'cell_type': row['cell_type'],
                    'oee': float(row.get('oee', 0.7)),
                    'hours_per_day': float(row.get('hours_per_day', 16)),
                    'base_risk': float(row.get('base_risk', 0.1)),
                    'is_active': row.get('is_active', True),
                    'notes': row.get('notes', '')
                }
            )
            if created:
                print(f"  ✓ Celda creada: {cell}")
            else:
                print(f"  - Celda ya existe: {cell}")
                
        except HotCell.DoesNotExist:
            print(f"  ✗ Hot Cell no encontrada: {row['hotcell_name']}")


def import_resources_from_csv(file_path):
    """Importar Recursos desde CSV"""
    print("Importando Recursos...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        try:
            cell = Cell.objects.get(
                hotcell__name=row['hotcell_name'],
                name=row['cell_name']
            )
            technique = Technique.objects.get(tech_id=row['technique_id'])
            
            resource, created = Resource.objects.get_or_create(
                cell=cell,
                technique=technique,
                defaults={
                    'resource_type': row['resource_type'],
                    'machines': int(row.get('machines', 1)),
                    'is_active': row.get('is_active', True),
                    'notes': row.get('notes', '')
                }
            )
            if created:
                print(f"  ✓ Recurso creado: {resource}")
            else:
                print(f"  - Recurso ya existe: {resource}")
                
        except (Cell.DoesNotExist, Technique.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")


def import_process_plans_from_csv(file_path):
    """Importar Planes de Proceso desde CSV"""
    print("Importando Planes de Proceso...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        plan, created = ProcessPlan.objects.get_or_create(
            name=row['name'],
            defaults={
                'description': row.get('description', ''),
                'allows_alt_paths': row.get('allows_alt_paths', False),
                'is_active': row.get('is_active', True)
            }
        )
        if created:
            print(f"  ✓ Plan de proceso creado: {plan}")
        else:
            print(f"  - Plan de proceso ya existe: {plan}")


def import_process_steps_from_csv(file_path):
    """Importar Pasos de Proceso desde CSV"""
    print("Importando Pasos de Proceso...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        try:
            plan = ProcessPlan.objects.get(name=row['plan_name'])
            technique = Technique.objects.get(tech_id=row['technique_id'])
            
            step, created = ProcessStep.objects.get_or_create(
                plan=plan,
                order=int(row['order']),
                defaults={
                    'technique': technique,
                    'optional': row.get('optional', False),
                    'alt_group': int(row.get('alt_group', 0)) if pd.notna(row.get('alt_group')) else None,
                    'notes': row.get('notes', '')
                }
            )
            if created:
                print(f"  ✓ Paso de proceso creado: {step}")
            else:
                print(f"  - Paso de proceso ya existe: {step}")
                
        except (ProcessPlan.DoesNotExist, Technique.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")


def import_sample_batches_from_csv(file_path):
    """Importar Lotes de Muestras desde CSV"""
    print("Importando Lotes de Muestras...")
    
    df = pd.read_csv(file_path)
    
    for _, row in df.iterrows():
        try:
            plan = ProcessPlan.objects.get(name=row['process_plan_name'])
            
            # Convertir fecha si está presente
            due_date = None
            if pd.notna(row.get('due_date')):
                due_date = pd.to_datetime(row['due_date']).date()
            
            batch, created = SampleBatch.objects.get_or_create(
                batch_id=row['batch_id'],
                defaults={
                    'process_plan': plan,
                    'sample_count': int(row['sample_count']),
                    'radiological_class': row['radiological_class'],
                    'priority': row.get('priority', 'Medium'),
                    'due_date': due_date,
                    'is_active': row.get('is_active', True),
                    'notes': row.get('notes', '')
                }
            )
            if created:
                print(f"  ✓ Lote de muestras creado: {batch}")
            else:
                print(f"  - Lote de muestras ya existe: {batch}")
                
        except ProcessPlan.DoesNotExist as e:
            print(f"  ✗ Error: {e}")


def create_sample_csv_files():
    """Crear archivos CSV de ejemplo para las nuevas entidades"""
    print("Creando archivos CSV de ejemplo...")
    
    # Hot Cells
    hotcells_data = {
        'name': ['Hot Cell CIEMAT', 'Hot Cell CERN'],
        'description': [
            'Hot Cell principal del CIEMAT para análisis de materiales nucleares',
            'Hot Cell del CERN para análisis de componentes'
        ],
        'location': ['CIEMAT, Madrid', 'CERN, Geneva'],
        'is_active': [True, True]
    }
    pd.DataFrame(hotcells_data).to_csv('data/hotcells.csv', index=False)
    print("  ✓ hotcells.csv creado")
    
    # Celdas
    cells_data = {
        'hotcell_name': ['Hot Cell CIEMAT', 'Hot Cell CIEMAT', 'Hot Cell CIEMAT', 'Hot Cell CIEMAT'],
        'name': ['HC-A', 'HC-B', 'HC-C', 'HC-D'],
        'cell_type': ['Reception', 'Metrology', 'Dimensional', 'Properties'],
        'oee': [0.8, 0.7, 0.75, 0.7],
        'hours_per_day': [16, 16, 16, 16],
        'base_risk': [0.1, 0.1, 0.1, 0.1],
        'is_active': [True, True, True, True]
    }
    pd.DataFrame(cells_data).to_csv('data/cells.csv', index=False)
    print("  ✓ cells.csv creado")
    
    # Recursos
    resources_data = {
        'hotcell_name': ['Hot Cell CIEMAT', 'Hot Cell CIEMAT', 'Hot Cell CIEMAT', 'Hot Cell CIEMAT'],
        'cell_name': ['HC-A', 'HC-B', 'HC-C', 'HC-D'],
        'technique_id': ['ID-001', 'MET-001', 'DIM-001', 'PROP-001'],
        'resource_type': ['Manipulator', 'Microscope', 'Saw', 'Grinder'],
        'machines': [1, 1, 1, 1],
        'is_active': [True, True, True, True]
    }
    pd.DataFrame(resources_data).to_csv('data/resources.csv', index=False)
    print("  ✓ resources.csv creado")
    
    # Planes de Proceso
    plans_data = {
        'name': ['Ruta CIEMAT Estándar', 'Ruta CERN Completa'],
        'description': [
            'Ruta estándar para análisis de muestras en Hot Cell CIEMAT',
            'Ruta completa para análisis en Hot Cell CERN'
        ],
        'allows_alt_paths': [False, True],
        'is_active': [True, True]
    }
    pd.DataFrame(plans_data).to_csv('data/process_plans.csv', index=False)
    print("  ✓ process_plans.csv creado")
    
    # Pasos de Proceso
    steps_data = {
        'plan_name': ['Ruta CIEMAT Estándar', 'Ruta CIEMAT Estándar', 'Ruta CIEMAT Estándar', 'Ruta CIEMAT Estándar'],
        'technique_id': ['ID-001', 'MET-001', 'DIM-001', 'PROP-001'],
        'order': [1, 2, 3, 4],
        'optional': [False, False, False, False],
        'alt_group': [None, None, None, None]
    }
    pd.DataFrame(steps_data).to_csv('data/process_steps.csv', index=False)
    print("  ✓ process_steps.csv creado")
    
    # Lotes de Muestras
    batches_data = {
        'batch_id': ['LOTE-001', 'LOTE-002', 'LOTE-003'],
        'process_plan_name': ['Ruta CIEMAT Estándar', 'Ruta CIEMAT Estándar', 'Ruta CERN Completa'],
        'sample_count': [5, 3, 2],
        'radiological_class': ['B', 'A', 'C'],
        'priority': ['High', 'Medium', 'Low'],
        'due_date': ['2024-02-15', '2024-02-28', '2024-03-15'],
        'is_active': [True, True, True]
    }
    pd.DataFrame(batches_data).to_csv('data/sample_batches.csv', index=False)
    print("  ✓ sample_batches.csv creado")


def main():
    """Función principal"""
    print("=== IMPORTADOR DE DATOS DE EXTENSIONES ===")
    
    # Crear directorio data si no existe
    os.makedirs('data', exist_ok=True)
    
    # Crear archivos CSV de ejemplo
    create_sample_csv_files()
    
    # Importar datos
    try:
        import_hotcells_from_csv('data/hotcells.csv')
        import_cells_from_csv('data/cells.csv')
        import_resources_from_csv('data/resources.csv')
        import_process_plans_from_csv('data/process_plans.csv')
        import_process_steps_from_csv('data/process_steps.csv')
        import_sample_batches_from_csv('data/sample_batches.csv')
        
        print("\n✅ Importación completada correctamente")
        
    except Exception as e:
        print(f"\n❌ Error en la importación: {str(e)}")


if __name__ == "__main__":
    main()
