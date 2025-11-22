#!/usr/bin/env python
"""
Script de configuración inicial para PIE Planner
"""
import os
import sys
import subprocess
from pathlib import Path

def setup_django():
    """Configurar Django y crear datos iniciales"""
    print("🔧 Configurando PIE Planner...")
    print("=" * 50)
    
    # Verificar que estamos en el directorio correcto
    if not Path("manage.py").exists():
        print("❌ Error: No se encontró manage.py")
        print("   Asegúrate de estar en el directorio del proyecto")
        return False
    
    try:
        # Crear migraciones
        print("🔄 Creando migraciones...")
        subprocess.run([sys.executable, "manage.py", "makemigrations"], check=True)
        print("✅ Migraciones creadas")
        
        # Aplicar migraciones
        print("🔄 Aplicando migraciones...")
        subprocess.run([sys.executable, "manage.py", "migrate"], check=True)
        print("✅ Migraciones aplicadas")
        
        # Crear superusuario si no existe
        print("🔄 Verificando superusuario...")
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            if not User.objects.filter(is_superuser=True).exists():
                print("   Creando superusuario...")
                User.objects.create_superuser(
                    username='admin',
                    email='admin@example.com',
                    password='admin123'
                )
                print("✅ Superusuario creado (admin/admin123)")
            else:
                print("✅ Superusuario ya existe")
        except Exception as e:
            print(f"⚠️  Error creando superusuario: {e}")
        
        # Crear datos iniciales
        print("🔄 Creando datos iniciales...")
        create_initial_data()
        
        print("\n🎉 Configuración completada exitosamente!")
        print("   Puedes ejecutar: python manage.py runserver")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error en la configuración: {e}")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def create_initial_data():
    """Crear datos iniciales básicos"""
    try:
        from planner.models import Weight, Property
        
        # Crear conjunto de pesos por defecto
        if not Weight.objects.exists():
            Weight.objects.create(
                name='Equilibrado',
                w_info=0.25,
                w_time=0.25,
                w_cell=0.25,
                w_risk=0.25,
                n0=3.0
            )
            print("   ✅ Conjunto de pesos por defecto creado")
        
        # Crear propiedades básicas
        if not Property.objects.exists():
            properties = [
                {'prop_id': 'mechanical_props', 'name': 'Propiedades Mecánicas', 'weight_vp': 0.3},
                {'prop_id': 'microstructure', 'name': 'Microestructura', 'weight_vp': 0.3},
                {'prop_id': 'chemical_comp', 'name': 'Composición Química', 'weight_vp': 0.2},
                {'prop_id': 'defects', 'name': 'Defectos y Fallos', 'weight_vp': 0.2},
            ]
            
            for prop_data in properties:
                Property.objects.create(**prop_data)
            print("   ✅ Propiedades básicas creadas")
            
    except Exception as e:
        print(f"   ⚠️  Error creando datos iniciales: {e}")

def main():
    """Función principal"""
    if setup_django():
        print("\n🚀 Para iniciar el servidor:")
        print("   python manage.py runserver")
        print("\n🌐 URLs importantes:")
        print("   Aplicación: http://127.0.0.1:8000/")
        print("   Admin: http://127.0.0.1:8000/admin/")
        print("   Usuario: admin / Contraseña: admin123")
    else:
        print("\n❌ La configuración falló. Revisa los errores anteriores.")

if __name__ == "__main__":
    main()
