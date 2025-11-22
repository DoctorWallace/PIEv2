"""
Casos de prueba para las extensiones del sistema PIE
"""
import os
import sys
import django
from datetime import datetime, timedelta

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

from planner.models import *
from planner.scheduler import PIEScheduler, SchedulingAnalyzer


def create_test_data():
    """Crear datos de prueba para validar las extensiones"""
    print("=== CREANDO DATOS DE PRUEBA ===")
    
    # 1. Crear Hot Cell CIEMAT
    hotcell, created = HotCell.objects.get_or_create(
        name="Hot Cell CIEMAT",
        defaults={
            'description': 'Hot Cell principal del CIEMAT para análisis de materiales nucleares',
            'location': 'CIEMAT, Madrid',
            'is_active': True
        }
    )
    print(f"Hot Cell creada: {hotcell}")
    
    # 2. Crear celdas dentro de la Hot Cell
    cells_data = [
        {'name': 'HC-A', 'cell_type': 'Reception', 'oee': 0.8, 'hours_per_day': 16},
        {'name': 'HC-B', 'cell_type': 'Metrology', 'oee': 0.7, 'hours_per_day': 16},
        {'name': 'HC-C', 'cell_type': 'Dimensional', 'oee': 0.75, 'hours_per_day': 16},
        {'name': 'HC-D', 'cell_type': 'Properties', 'oee': 0.7, 'hours_per_day': 16},
    ]
    
    cells = []
    for cell_data in cells_data:
        cell, created = Cell.objects.get_or_create(
            hotcell=hotcell,
            name=cell_data['name'],
            defaults={
                'cell_type': cell_data['cell_type'],
                'oee': cell_data['oee'],
                'hours_per_day': cell_data['hours_per_day'],
                'base_risk': 0.1,
                'is_active': True
            }
        )
        cells.append(cell)
        print(f"Celda creada: {cell}")
    
    # 3. Crear técnicas de prueba
    techniques_data = [
        {'tech_id': 'ID-001', 'technique': 'Identificación Visual', 'category': 'Initial', 'stage': '1. Recepción y control inicial', 'duration_hr': 0.5, 'setup_hr': 0.1, 'hotcell': True},
        {'tech_id': 'MET-001', 'technique': 'Metrología Dimensional', 'category': 'Mechanical', 'stage': '2. Análisis mecánico', 'duration_hr': 2.0, 'setup_hr': 0.5, 'hotcell': True},
        {'tech_id': 'DIM-001', 'technique': 'Medición Dimensional', 'category': 'Mechanical', 'stage': '3. Análisis microestructural', 'duration_hr': 1.5, 'setup_hr': 0.3, 'hotcell': True},
        {'tech_id': 'PROP-001', 'technique': 'Análisis de Propiedades', 'category': 'Mechanical', 'stage': '4. Análisis químico', 'duration_hr': 3.0, 'setup_hr': 1.0, 'hotcell': True},
    ]
    
    techniques = []
    for tech_data in techniques_data:
        technique, created = Technique.objects.get_or_create(
            tech_id=tech_data['tech_id'],
            defaults=tech_data
        )
        techniques.append(technique)
        print(f"Técnica creada: {technique}")
    
    # 4. Crear recursos en las celdas
    resources_data = [
        {'cell': cells[0], 'technique': techniques[0], 'resource_type': 'Manipulator', 'machines': 1},
        {'cell': cells[1], 'technique': techniques[1], 'resource_type': 'Microscope', 'machines': 1},
        {'cell': cells[2], 'technique': techniques[2], 'resource_type': 'Saw', 'machines': 1},
        {'cell': cells[3], 'technique': techniques[3], 'resource_type': 'Grinder', 'machines': 1},
    ]
    
    resources = []
    for res_data in resources_data:
        resource, created = Resource.objects.get_or_create(
            cell=res_data['cell'],
            technique=res_data['technique'],
            defaults={
                'resource_type': res_data['resource_type'],
                'machines': res_data['machines'],
                'is_active': True
            }
        )
        resources.append(resource)
        print(f"Recurso creado: {resource}")
    
    # 5. Crear plan de proceso
    process_plan, created = ProcessPlan.objects.get_or_create(
        name="Ruta CIEMAT Estándar",
        defaults={
            'description': 'Ruta estándar para análisis de muestras en Hot Cell CIEMAT',
            'allows_alt_paths': False,
            'is_active': True
        }
    )
    print(f"Plan de proceso creado: {process_plan}")
    
    # 6. Crear pasos del proceso
    steps_data = [
        {'plan': process_plan, 'technique': techniques[0], 'order': 1, 'optional': False},
        {'plan': process_plan, 'technique': techniques[1], 'order': 2, 'optional': False},
        {'plan': process_plan, 'technique': techniques[2], 'order': 3, 'optional': False},
        {'plan': process_plan, 'technique': techniques[3], 'order': 4, 'optional': False},
    ]
    
    steps = []
    for step_data in steps_data:
        step, created = ProcessStep.objects.get_or_create(
            plan=step_data['plan'],
            order=step_data['order'],
            defaults={
                'technique': step_data['technique'],
                'optional': step_data['optional']
            }
        )
        steps.append(step)
        print(f"Paso de proceso creado: {step}")
    
    # 7. Crear lotes de muestras
    sample_batches_data = [
        {
            'batch_id': 'LOTE-001',
            'process_plan': process_plan,
            'sample_count': 5,
            'radiological_class': 'B',
            'priority': 'High',
            'due_date': datetime.now().date() + timedelta(days=30)
        },
        {
            'batch_id': 'LOTE-002',
            'process_plan': process_plan,
            'sample_count': 3,
            'radiological_class': 'A',
            'priority': 'Medium',
            'due_date': datetime.now().date() + timedelta(days=45)
        }
    ]
    
    sample_batches = []
    for batch_data in sample_batches_data:
        batch, created = SampleBatch.objects.get_or_create(
            batch_id=batch_data['batch_id'],
            defaults=batch_data
        )
        sample_batches.append(batch)
        print(f"Lote de muestras creado: {batch}")
    
    # 8. Crear ruta para el escenario
    route, _ = Route.objects.get_or_create(name="Ruta CIEMAT Escenario")
    for idx, tech in enumerate(techniques, start=1):
        RouteStep.objects.get_or_create(
            route=route,
            order=idx,
            defaults={'technique': tech, 'batch_size': 1, 'unattended_frac': 0.0}
        )

    # 9. Crear escenario y pesos
    scenario, created = Scenario.objects.get_or_create(
        name="Escenario CIEMAT Test",
        defaults={
            'route': route,
            'n_samples': 8,
            'description': 'Escenario de prueba para validación de extensiones',
            'ship_days_between_stages': 0.5,
            'base_risk': 0.1
        }
    )
    print(f"Escenario creado: {scenario}")
    
    weight_set, created = Weight.objects.get_or_create(
        name="Pesos CIEMAT Test",
        defaults={
            'w_info': 0.3,
            'w_time': 0.3,
            'w_cell': 0.2,
            'w_risk': 0.2,
            'n0': 3.0
        }
    )
    print(f"Conjunto de pesos creado: {weight_set}")
    
    return {
        'hotcell': hotcell,
        'cells': cells,
        'techniques': techniques,
        'resources': resources,
        'process_plan': process_plan,
        'steps': steps,
        'sample_batches': sample_batches,
        'scenario': scenario,
        'weight_set': weight_set
    }


def test_scheduler():
    """Probar el scheduler con datos de prueba"""
    print("\n=== PROBANDO SCHEDULER ===")
    
    # Obtener datos de prueba
    test_data = create_test_data()
    
    try:
        # Crear scheduler
        scheduler = PIEScheduler()
        print("Scheduler creado correctamente")
        
        # Probar construcción del modelo
        model = scheduler.build_scheduling_model(
            test_data['scenario'],
            test_data['weight_set'],
            test_data['sample_batches'],
            'suggested'
        )
        print("Modelo de programación construido correctamente")
        
        # Probar resolución (con tiempo limitado para prueba)
        solution = scheduler.solve(time_limit_seconds=10)
        print(f"Solución obtenida: {solution}")
        
        return True
        
    except Exception as e:
        print(f"Error en el scheduler: {str(e)}")
        return False


def test_analytics():
    """Probar análisis de resultados"""
    print("\n=== PROBANDO ANÁLISIS ===")
    
    try:
        # Obtener resultados recientes
        results = SchedulingResult.objects.all()[:5]
        print(f"Resultados encontrados: {len(results)}")
        
        for result in results:
            # Probar análisis de Gantt
            gantt_data = SchedulingAnalyzer.get_gantt_data(result)
            print(f"Gantt data para {result}: {len(gantt_data)} elementos")
            
            # Probar análisis de utilización
            utilization = SchedulingAnalyzer.get_utilization_analysis(result)
            print(f"Utilización para {result}: {utilization}")
            
            # Probar análisis de cuellos de botella
            bottlenecks = SchedulingAnalyzer.get_bottleneck_analysis(result)
            print(f"Cuellos de botella para {result}: {len(bottlenecks)}")
        
        return True
        
    except Exception as e:
        print(f"Error en el análisis: {str(e)}")
        return False


def test_hierarchy():
    """Probar la jerarquía HotCell -> Cell -> Resource"""
    print("\n=== PROBANDO JERARQUÍA ===")
    
    try:
        # Obtener Hot Cell
        hotcell = HotCell.objects.first()
        if not hotcell:
            print("No hay Hot Cells disponibles")
            return False
        
        print(f"Hot Cell: {hotcell}")
        
        # Obtener celdas
        cells = Cell.objects.filter(hotcell=hotcell)
        print(f"Celdas en {hotcell}: {len(cells)}")
        
        for cell in cells:
            print(f"  - {cell}")
            
            # Obtener recursos
            resources = Resource.objects.filter(cell=cell)
            print(f"    Recursos en {cell}: {len(resources)}")
            
            for resource in resources:
                print(f"      - {resource}")
        
        return True
        
    except Exception as e:
        print(f"Error en la jerarquía: {str(e)}")
        return False


def test_process_plans():
    """Probar planes de proceso y rutas"""
    print("\n=== PROBANDO PLANES DE PROCESO ===")
    
    try:
        # Obtener planes de proceso
        plans = ProcessPlan.objects.all()
        print(f"Planes de proceso: {len(plans)}")
        
        for plan in plans:
            print(f"Plan: {plan}")
            
            # Obtener pasos
            steps = ProcessStep.objects.filter(plan=plan).order_by('order')
            print(f"  Pasos: {len(steps)}")
            
            for step in steps:
                print(f"    {step.order}. {step.technique.tech_id} - {step.technique.technique}")
        
        return True
        
    except Exception as e:
        print(f"Error en planes de proceso: {str(e)}")
        return False


def main():
    """Función principal de prueba"""
    print("=== INICIANDO PRUEBAS DE EXTENSIONES PIE ===")
    
    # Crear datos de prueba
    test_data = create_test_data()
    
    # Ejecutar pruebas
    tests = [
        ("Jerarquía HotCell->Cell->Resource", test_hierarchy),
        ("Planes de Proceso", test_process_plans),
        ("Scheduler", test_scheduler),
        ("Análisis", test_analytics),
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"\n--- Ejecutando: {test_name} ---")
        results[test_name] = test_func()
    
    # Resumen de resultados
    print("\n=== RESUMEN DE PRUEBAS ===")
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{test_name}: {status}")
    
    passed = sum(results.values())
    total = len(results)
    print(f"\nPruebas pasadas: {passed}/{total}")
    
    if passed == total:
        print("🎉 ¡Todas las pruebas pasaron correctamente!")
    else:
        print("⚠️  Algunas pruebas fallaron. Revisar implementación.")


if __name__ == "__main__":
    main()
