#!/usr/bin/env python
"""
Script de inicio rápido para PIE Planner
"""
import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Verificar versión de Python"""
    if sys.version_info < (3, 8):
        print("❌ Error: Se requiere Python 3.8 o superior")
        print(f"   Versión actual: {sys.version}")
        return False
    print(f"✅ Python {sys.version.split()[0]} - OK")
    return True

def check_dependencies():
    """Verificar dependencias instaladas"""
    try:
        import django
        import pandas
        import numpy
        import matplotlib
        print("✅ Dependencias principales - OK")
        return True
    except ImportError as e:
        print(f"❌ Dependencias faltantes: {e}")
        print("   Ejecuta: pip install -r requirements.txt")
        return False

def setup_database():
    """Configurar base de datos"""
    try:
        print("🔄 Configurando base de datos...")
        subprocess.run([sys.executable, "manage.py", "makemigrations"], check=True)
        subprocess.run([sys.executable, "manage.py", "migrate"], check=True)
        print("✅ Base de datos configurada - OK")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error configurando base de datos: {e}")
        return False

def import_data():
    """Importar datos CSV si existen"""
    data_dir = Path("data")
    if data_dir.exists() and any(data_dir.glob("*.csv")):
        try:
            print("🔄 Importando datos CSV...")
            subprocess.run([sys.executable, "import_csv_data.py"], check=True)
            print("✅ Datos importados - OK")
        except subprocess.CalledProcessError as e:
            print(f"⚠️  Error importando datos: {e}")
            print("   Puedes importar manualmente más tarde")
    else:
        print("ℹ️  No se encontraron archivos CSV en data/")

def create_superuser():
    """Crear superusuario si no existe"""
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if not User.objects.filter(is_superuser=True).exists():
            print("🔄 Creando superusuario...")
            print("   Usuario: admin")
            print("   Email: admin@example.com")
            print("   Contraseña: admin123")
            
            User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123'
            )
            print("✅ Superusuario creado - OK")
        else:
            print("ℹ️  Superusuario ya existe")
    except Exception as e:
        print(f"⚠️  Error creando superusuario: {e}")

def start_server():
    """Iniciar servidor de desarrollo"""
    try:
        print("\n🚀 Iniciando servidor de desarrollo...")
        print("   URL: http://127.0.0.1:8000/")
        print("   Admin: http://127.0.0.1:8000/admin/")
        print("   Usuario: admin / Contraseña: admin123")
        print("\n   Presiona Ctrl+C para detener el servidor\n")
        
        subprocess.run([sys.executable, "manage.py", "runserver"])
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido")
    except Exception as e:
        print(f"❌ Error iniciando servidor: {e}")

def main():
    """Función principal"""
    print("=" * 50)
    print("🎯 PIE Planner - Inicio Rápido")
    print("=" * 50)
    
    # Verificaciones
    if not check_python_version():
        return
    
    if not check_dependencies():
        return
    
    # Configuración
    if not setup_database():
        return
    
    # Importar datos
    import_data()
    
    # Crear superusuario
    create_superuser()
    
    # Iniciar servidor
    start_server()

if __name__ == "__main__":
    main()
