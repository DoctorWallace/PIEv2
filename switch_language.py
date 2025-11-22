#!/usr/bin/env python3
"""
Script para cambiar el idioma de la aplicación PIE Planner
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pie_planner.settings')
django.setup()

def switch_to_english():
    """Cambiar a inglés"""
    print("🌍 SWITCHING TO ENGLISH")
    print("=" * 40)
    
    # Leer settings.py
    with open('pie_planner/settings.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Cambiar configuración
    content = content.replace("LANGUAGE_CODE = 'es-es'", "LANGUAGE_CODE = 'en-us'")
    content = content.replace("LANGUAGE_CODE = 'en-us'", "LANGUAGE_CODE = 'en-us'")  # Ya está en inglés
    
    # Escribir archivo
    with open('pie_planner/settings.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Language changed to English")
    print("✅ Templates will show English text")
    print("✅ Interface language: English")
    
    return True

def switch_to_spanish():
    """Cambiar a español"""
    print("🌍 CAMBIANDO A ESPAÑOL")
    print("=" * 40)
    
    # Leer settings.py
    with open('pie_planner/settings.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Cambiar configuración
    content = content.replace("LANGUAGE_CODE = 'en-us'", "LANGUAGE_CODE = 'es-es'")
    
    # Escribir archivo
    with open('pie_planner/settings.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Idioma cambiado a Español")
    print("✅ Los templates mostrarán texto en español")
    print("✅ Idioma de interfaz: Español")
    
    return True

def show_current_language():
    """Mostrar idioma actual"""
    with open('pie_planner/settings.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    if "LANGUAGE_CODE = 'en-us'" in content:
        print("🌍 Current Language: ENGLISH")
        return 'en'
    elif "LANGUAGE_CODE = 'es-es'" in content:
        print("🌍 Idioma Actual: ESPAÑOL")
        return 'es'
    else:
        print("❓ Unknown language configuration")
        return 'unknown'

def main():
    """Función principal"""
    print("🚀 PIE PLANNER - LANGUAGE SWITCHER")
    print("=" * 50)
    
    current = show_current_language()
    
    print(f"\n📋 Available Options:")
    print("1. Switch to English")
    print("2. Switch to Spanish")
    print("3. Show current language")
    print("4. Exit")
    
    try:
        choice = input(f"\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            switch_to_english()
            print(f"\n🎉 SUCCESS: Application is now in English!")
            print("   • Templates will show English text")
            print("   • Interface language: English")
            print("   • Restart server to see changes")
            
        elif choice == '2':
            switch_to_spanish()
            print(f"\n🎉 ÉXITO: La aplicación está ahora en español!")
            print("   • Los templates mostrarán texto en español")
            print("   • Idioma de interfaz: Español")
            print("   • Reinicia el servidor para ver los cambios")
            
        elif choice == '3':
            show_current_language()
            
        elif choice == '4':
            print("👋 Goodbye!")
            return
            
        else:
            print("❌ Invalid choice. Please try again.")
            
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()

