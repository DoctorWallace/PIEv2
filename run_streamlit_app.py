#!/usr/bin/env python3
"""
Script de inicio para la aplicación Streamlit PIE Time Calculator
"""

import subprocess
import sys
import os

def main():
    """Ejecutar la aplicación Streamlit"""
    print("🚀 Iniciando PIE Time Calculator - Streamlit App")
    print("=" * 50)
    
    # Verificar que streamlit esté instalado
    try:
        import streamlit
        print(f"✅ Streamlit {streamlit.__version__} encontrado")
    except ImportError:
        print("❌ Streamlit no está instalado")
        print("💡 Instala con: pip install streamlit pandas")
        return
    
    # Verificar que pandas esté instalado
    try:
        import pandas
        print(f"✅ Pandas {pandas.__version__} encontrado")
    except ImportError:
        print("❌ Pandas no está instalado")
        print("💡 Instala con: pip install pandas")
        return
    
    # Ejecutar la aplicación
    print("\n🌐 Abriendo aplicación en el navegador...")
    print("📍 URL: http://localhost:8501")
    print("⏹️  Para detener: Ctrl+C")
    print("-" * 50)
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            "pie_time_app.py",
            "--server.port", "8501",
            "--server.address", "localhost",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Aplicación detenida por el usuario")
    except Exception as e:
        print(f"❌ Error al ejecutar la aplicación: {e}")

if __name__ == "__main__":
    main()
