#!/usr/bin/env python
"""
Script para ejecutar el servidor PIE Planner
"""
import os
import sys
import subprocess
from pathlib import Path

def main():
    """Función principal para ejecutar el servidor"""
    print("🚀 Iniciando PIE Planner...")
    print("=" * 50)
    
    # Verificar que estamos en el directorio correcto
    if not Path("manage.py").exists():
        print("❌ Error: No se encontró manage.py")
        print("   Asegúrate de estar en el directorio del proyecto")
        return
    
    # Verificar que Django está instalado
    try:
        import django
        print(f"✅ Django {django.get_version()} - OK")
    except ImportError:
        print("❌ Error: Django no está instalado")
        print("   Ejecuta: pip install -r requirements.txt")
        return
    
    # Verificar base de datos
    try:
        print("🔄 Verificando base de datos...")
        subprocess.run([sys.executable, "manage.py", "check"], check=True, capture_output=True)
        print("✅ Base de datos - OK")
    except subprocess.CalledProcessError:
        print("⚠️  Configurando base de datos...")
        try:
            subprocess.run([sys.executable, "manage.py", "makemigrations"], check=True)
            subprocess.run([sys.executable, "manage.py", "migrate"], check=True)
            print("✅ Base de datos configurada - OK")
        except subprocess.CalledProcessError as e:
            print(f"❌ Error configurando base de datos: {e}")
            return
    
    # Iniciar servidor
    print("\n🌐 Iniciando servidor web...")
    print("   URL: http://127.0.0.1:8000/")
    print("   Admin: http://127.0.0.1:8000/admin/")
    print("\n   Presiona Ctrl+C para detener el servidor\n")
    
    try:
        subprocess.run([sys.executable, "manage.py", "runserver"])
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido")
    except Exception as e:
        print(f"❌ Error iniciando servidor: {e}")

if __name__ == "__main__":
    main()
