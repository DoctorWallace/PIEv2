"""
Script para probar las URLs del sistema
"""
import os
import sys
import django
from django.urls import reverse

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

def test_urls():
    """Probar las URLs principales"""
    print("=== PROBANDO URLs ===")
    
    try:
        # Probar URL de escenarios
        url = reverse('planner:scenario_list')
        print(f"✓ scenario_list: {url}")
        
        # Probar URL de técnicas
        url = reverse('planner:technique_list')
        print(f"✓ technique_list: {url}")
        
        # Probar URL de laboratorios
        url = reverse('planner:lab_list')
        print(f"✓ lab_list: {url}")
        
        # Probar URL de dashboard
        url = reverse('planner:dashboard')
        print(f"✓ dashboard: {url}")
        
        # Probar URLs de nuevas entidades
        url = reverse('planner:hotcell_list')
        print(f"✓ hotcell_list: {url}")
        
        url = reverse('planner:cell_list')
        print(f"✓ cell_list: {url}")
        
        url = reverse('planner:resource_list')
        print(f"✓ resource_list: {url}")
        
        url = reverse('planner:processplan_list')
        print(f"✓ processplan_list: {url}")
        
        url = reverse('planner:samplebatch_list')
        print(f"✓ samplebatch_list: {url}")
        
        url = reverse('planner:scheduling')
        print(f"✓ scheduling: {url}")
        
        print("\n✅ Todas las URLs funcionan correctamente")
        return True
        
    except Exception as e:
        print(f"❌ Error en URLs: {str(e)}")
        return False

if __name__ == "__main__":
    test_urls()
