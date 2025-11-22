#!/usr/bin/env python
"""
Script para importar datos CSV existentes a la base de datos Django
"""
import os
import sys
import django
import pandas as pd
from pathlib import Path

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from planner.models import *

def import_techniques():
    """Importar técnicas desde CSV"""
    csv_path = Path('data/techniques.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} técnicas...")
    
    for _, row in df.iterrows():
        technique, created = Technique.objects.get_or_create(
            tech_id=row['tech_id'],
            defaults={
                'technique': row['technique'],
                'category': row['category'],
                'stage': row['stage'],
                'duration_hr': float(row['duration_hr']),
                'hotcell': bool(row['hotcell']),
                'setup_hr': float(row['setup_hr']),
                'notes': row.get('notes', '')
            }
        )
        if created:
            print(f"  ✓ Creada: {technique.tech_id}")
        else:
            print(f"  - Ya existe: {technique.tech_id}")

def import_labs():
    """Importar laboratorios desde CSV"""
    csv_path = Path('data/labs.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} laboratorios...")
    
    for _, row in df.iterrows():
        lab_name = row.get('name') or row.get('lab')
        if not lab_name:
            continue
        lab_type = row.get('type') or row.get('typology') or 'Conventional'
        hours = float(row.get('working_hours_per_day', row.get('hours_per_day', 8.0)))
        lab, created = Lab.objects.get_or_create(
            name=lab_name,
            defaults={
                'type': lab_type,
                'country': row.get('country', ''),
                'working_hours_per_day': hours,
                'oee': float(row.get('OEE', 0.7)),
                'base_risk': float(row.get('base_risk', 0.1)),
                'notes': row.get('notes', '')
            }
        )
        if created:
            print(f"  ✓ Creado: {lab.name}")
        else:
            print(f"  - Ya existe: {lab.name}")

def import_scenarios():
    """Importar escenarios desde CSV"""
    csv_path = Path('data/scenarios.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} escenarios...")
    
    for _, row in df.iterrows():
        scenario_name = row.get('scenario') or row.get('name')
        route_name = row.get('route')
        route = Route.objects.filter(name=route_name).first() if route_name else None
        hotcell_conf_name = row.get('hotcell_config')
        hotcell_cfg = (
            HotCellConfig.objects.filter(name=hotcell_conf_name).first()
            if hotcell_conf_name
            else None
        )
        n_samples = int(row.get('n_samples', row.get('samples', 1) or 1))
        scenario, created = Scenario.objects.get_or_create(
            name=scenario_name,
            defaults={
                'route': route,
                'hotcell_config': hotcell_cfg,
                'n_samples': n_samples,
                'description': row.get('description', ''),
                'ship_days_between_stages': float(row.get('ship_days_between_stages', 0.0)),
                'base_risk': float(row.get('base_risk', 0.1))
            }
        )
        if created:
            print(f"  ✓ Creado: {scenario.name}")
        else:
            print(f"  - Ya existe: {scenario.name}")

def import_allocations():
    """Importar asignaciones desde CSV"""
    csv_path = Path('data/allocations.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} asignaciones...")
    
    for _, row in df.iterrows():
        try:
            scenario = Scenario.objects.get(name=row['scenario'])
            lab = Lab.objects.get(name=row['lab'])
            technique = Technique.objects.get(tech_id=row['tech_id'])
            
            allocation, created = Allocation.objects.get_or_create(
                scenario=scenario,
                lab=lab,
                technique=technique,
                defaults={'samples': int(row['samples'])}
            )
            if created:
                print(f"  ✓ Creada: {scenario.name} - {lab.name} - {technique.tech_id}")
            else:
                print(f"  - Ya existe: {scenario.name} - {lab.name} - {technique.tech_id}")
        except (Scenario.DoesNotExist, Lab.DoesNotExist, Technique.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")

def import_lab_units():
    """Importar unidades de laboratorio desde CSV"""
    csv_path = Path('data/lab_units.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} unidades de laboratorio...")
    
    for _, row in df.iterrows():
        try:
            lab = Lab.objects.get(name=row['lab'])
            technique = Technique.objects.get(tech_id=row['tech_id'])
            
            lab_unit, created = LabUnit.objects.get_or_create(
                lab=lab,
                technique=technique,
                defaults={'machines': int(row['machines'])}
            )
            if created:
                print(f"  ✓ Creada: {lab.name} - {technique.tech_id}")
            else:
                print(f"  - Ya existe: {lab.name} - {technique.tech_id}")
        except (Lab.DoesNotExist, Technique.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")

def import_properties():
    """Importar propiedades desde CSV"""
    csv_path = Path('data/properties.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} propiedades...")
    
    for _, row in df.iterrows():
        property_obj, created = Property.objects.get_or_create(
            prop_id=row['prop_id'],
            defaults={
                'name': row.get('name', row['prop_id']),
                'weight_vp': float(row.get('weight_vp', 0.1)),
                'include': bool(row.get('include', True))
            }
        )
        if created:
            print(f"  ✓ Creada: {property_obj.prop_id}")
        else:
            print(f"  - Ya existe: {property_obj.prop_id}")

def import_coverage():
    """Importar coberturas desde CSV"""
    csv_path = Path('data/coverage.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} coberturas...")
    
    for _, row in df.iterrows():
        try:
            technique = Technique.objects.get(tech_id=row['tech_id'])
            property_obj = Property.objects.get(prop_id=row['prop_id'])
            
            coverage, created = Coverage.objects.get_or_create(
                technique=technique,
                property=property_obj,
                defaults={'coverage': float(row['coverage'])}
            )
            if created:
                print(f"  ✓ Creada: {technique.tech_id} - {property_obj.prop_id}")
            else:
                print(f"  - Ya existe: {technique.tech_id} - {property_obj.prop_id}")
        except (Technique.DoesNotExist, Property.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")

def import_synergies():
    """Importar sinergias desde CSV"""
    csv_path = Path('data/synergies.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} sinergias...")
    
    for _, row in df.iterrows():
        try:
            tech1 = Technique.objects.get(tech_id=row['tech1'])
            tech2 = Technique.objects.get(tech_id=row['tech2'])
            
            synergy, created = Synergy.objects.get_or_create(
                tech1=tech1,
                tech2=tech2,
                defaults={'s_value': float(row['s_value'])}
            )
            if created:
                print(f"  ✓ Creada: {tech1.tech_id} - {tech2.tech_id}")
            else:
                print(f"  - Ya existe: {tech1.tech_id} - {tech2.tech_id}")
        except Technique.DoesNotExist as e:
            print(f"  ✗ Error: {e}")

def import_logistics():
    """Importar logística desde CSV"""
    csv_path = Path('data/logistics.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} logísticas...")
    
    for _, row in df.iterrows():
        try:
            scenario = Scenario.objects.get(name=row['scenario'])
            origen = Lab.objects.get(name=row['origen'])
            destino = Lab.objects.get(name=row['destino'])
            
            logistics, created = Logistics.objects.get_or_create(
                scenario=scenario,
                origen=origen,
                destino=destino,
                defaults={
                    'ship_days': float(row.get('ship_days', 0.0)),
                    'docs_days': float(row.get('docs_days', 0.0)),
                    'customs': float(row.get('customs', 0.0)),
                    'risk_penalty': float(row.get('risk_penalty', 0.0))
                }
            )
            if created:
                print(f"  ✓ Creada: {scenario.name} - {origen.name} → {destino.name}")
            else:
                print(f"  - Ya existe: {scenario.name} - {origen.name} → {destino.name}")
        except (Scenario.DoesNotExist, Lab.DoesNotExist) as e:
            print(f"  ✗ Error: {e}")

def import_weights():
    """Importar pesos desde CSV"""
    csv_path = Path('data/weights.csv')
    if not csv_path.exists():
        print(f"No se encontró {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Importando {len(df)} conjuntos de pesos...")
    
    for _, row in df.iterrows():
        weight, created = Weight.objects.get_or_create(
            name=row.get('name', 'Default'),
            defaults={
                'w_info': float(row.get('w_info', 0.25)),
                'w_time': float(row.get('w_time', 0.25)),
                'w_cell': float(row.get('w_cell', 0.25)),
                'w_risk': float(row.get('w_risk', 0.25)),
                'n0': float(row.get('n0', 3.0))
            }
        )
        if created:
            print(f"  ✓ Creado: {weight.name}")
        else:
            print(f"  - Ya existe: {weight.name}")

def main():
    """Función principal de importación"""
    print("=== Importación de datos CSV a Django ===")
    print()
    
    # Verificar que existe el directorio data
    if not Path('data').exists():
        print("Error: No se encontró el directorio 'data'")
        return
    
    try:
        import_techniques()
        print()
        import_labs()
        print()
        import_scenarios()
        print()
        import_properties()
        print()
        import_weights()
        print()
        import_lab_units()
        print()
        import_allocations()
        print()
        import_coverage()
        print()
        import_synergies()
        print()
        import_logistics()
        print()
        
        print("=== Importación completada ===")
        print(f"Técnicas: {Technique.objects.count()}")
        print(f"Laboratorios: {Lab.objects.count()}")
        print(f"Escenarios: {Scenario.objects.count()}")
        print(f"Propiedades: {Property.objects.count()}")
        print(f"Pesos: {Weight.objects.count()}")
        print(f"Unidades de Lab: {LabUnit.objects.count()}")
        print(f"Asignaciones: {Allocation.objects.count()}")
        print(f"Coberturas: {Coverage.objects.count()}")
        print(f"Sinergias: {Synergy.objects.count()}")
        print(f"Logísticas: {Logistics.objects.count()}")
        
    except Exception as e:
        print(f"Error durante la importación: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
