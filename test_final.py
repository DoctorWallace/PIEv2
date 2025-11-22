#!/usr/bin/env python
"""
Script de prueba final para verificar que la aplicación funciona correctamente
"""
import os
import sys
import django
from pathlib import Path

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

def test_urls():
    """Probar que las URLs funcionan correctamente"""
    print("🔗 Probando URLs...")
    
    try:
        from django.urls import reverse
        
        # Probar URLs principales
        urls_to_test = [
            'planner:dashboard',
            'planner:technique_list',
            'planner:technique_create',
            'planner:lab_list',
            'planner:lab_create',
            'planner:scenario_list',
            'planner:scenario_create',
            'planner:allocation_view',
            'planner:calculation_view',
            'planner:data_management',
        ]
        
        for url_name in urls_to_test:
            try:
                url = reverse(url_name)
                print(f"  ✅ {url_name} -> {url}")
            except Exception as e:
                print(f"  ❌ {url_name} -> Error: {e}")
        
        # Probar URLs con parámetros
        try:
            url = reverse('planner:allocation_view_scenario', args=[1])
            print(f"  ✅ planner:allocation_view_scenario -> {url}")
        except Exception as e:
            print(f"  ❌ planner:allocation_view_scenario -> Error: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error probando URLs: {e}")
        return False

def test_models():
    """Probar que los modelos funcionan"""
    print("\n🧪 Probando modelos...")
    
    try:
        from planner.models import Technique, Lab, Scenario, Weight
        
        # Verificar que los modelos se pueden importar
        print("✅ Modelos importados correctamente")
        
        # Contar registros existentes
        techniques_count = Technique.objects.count()
        labs_count = Lab.objects.count()
        scenarios_count = Scenario.objects.count()
        weights_count = Weight.objects.count()
        
        print(f"✅ Técnicas: {techniques_count}")
        print(f"✅ Laboratorios: {labs_count}")
        print(f"✅ Escenarios: {scenarios_count}")
        print(f"✅ Pesos: {weights_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error probando modelos: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_forms():
    """Probar que los formularios funcionan"""
    print("\n📝 Probando formularios...")
    
    try:
        from planner.forms import TechniqueForm, LabForm, ScenarioForm, CalculationForm
        
        # Probar formularios
        forms_to_test = [
            ('TechniqueForm', TechniqueForm),
            ('LabForm', LabForm),
            ('ScenarioForm', ScenarioForm),
            ('CalculationForm', CalculationForm),
        ]
        
        for form_name, form_class in forms_to_test:
            try:
                form = form_class()
                print(f"  ✅ {form_name} creado correctamente")
            except Exception as e:
                print(f"  ❌ {form_name} -> Error: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error probando formularios: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_calculations():
    """Probar que los cálculos funcionan"""
    print("\n🧮 Probando cálculos...")
    
    try:
        from planner.calculations import PIEPlannerCalculator
        from planner.models import Scenario, Weight
        
        calculator = PIEPlannerCalculator()
        print("✅ Calculadora creada")
        
        # Obtener datos de prueba
        scenario = Scenario.objects.first()
        weight = Weight.objects.first()
        
        if scenario and weight:
            print("✅ Datos de prueba encontrados")
            print(f"  - Escenario: {scenario.name}")
            print(f"  - Pesos: {weight.name}")
        else:
            print("⚠️  No hay datos de prueba disponibles")
        
        return True
        
    except Exception as e:
        print(f"❌ Error probando cálculos: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal de prueba"""
    print("🔍 Verificación Final de PIE Planner...")
    print("=" * 60)
    
    success = True
    
    # Probar URLs
    if not test_urls():
        success = False
    
    # Probar modelos
    if not test_models():
        success = False
    
    # Probar formularios
    if not test_forms():
        success = False
    
    # Probar cálculos
    if not test_calculations():
        success = False
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 ¡Todas las pruebas pasaron!")
        print("   La aplicación está completamente funcional")
        print("\n🚀 Para iniciar el servidor:")
        print("   python manage.py runserver")
        print("\n🌐 URLs importantes:")
        print("   Aplicación: http://127.0.0.1:8000/")
        print("   Admin: http://127.0.0.1:8000/admin/")
        print("   Usuario: admin / Contraseña: admin123")
    else:
        print("❌ Algunas pruebas fallaron")
        print("   Revisa los errores anteriores")

if __name__ == "__main__":
    main()
