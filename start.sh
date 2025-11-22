#!/bin/bash

echo "========================================"
echo "   PIE Planner - Inicio Rápido"
echo "========================================"
echo

# Verificar que Python está instalado
if ! command -v python &> /dev/null; then
    echo "Error: Python no está instalado o no está en el PATH"
    exit 1
fi

# Verificar que estamos en el directorio correcto
if [ ! -f "manage.py" ]; then
    echo "Error: No se encontró manage.py"
    echo "Asegúrate de estar en el directorio del proyecto"
    exit 1
fi

echo "Configurando base de datos..."
python manage.py makemigrations --noinput
python manage.py migrate --noinput

echo
echo "Creando superusuario si no existe..."
echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@example.com', 'admin123') if not User.objects.filter(username='admin').exists() else print('Usuario admin ya existe')" | python manage.py shell

echo
echo "========================================"
echo "   Servidor iniciando..."
echo "========================================"
echo
echo "URL: http://127.0.0.1:8000/"
echo "Admin: http://127.0.0.1:8000/admin/"
echo "Usuario: admin"
echo "Contraseña: admin123"
echo
echo "Presiona Ctrl+C para detener el servidor"
echo

python manage.py runserver 127.0.0.1:8000
