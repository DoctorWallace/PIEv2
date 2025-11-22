@echo off
echo ========================================
echo    PIE Planner - Inicio Rapido
echo ========================================
echo.

REM Verificar que Python esta instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python no esta instalado o no esta en el PATH
    pause
    exit /b 1
)

REM Verificar que estamos en el directorio correcto
if not exist "manage.py" (
    echo Error: No se encontro manage.py
    echo Asegurate de estar en el directorio del proyecto
    pause
    exit /b 1
)

echo Configurando base de datos...
python manage.py makemigrations --noinput
python manage.py migrate --noinput

echo.
echo Creando superusuario si no existe...
echo from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@example.com', 'admin123') if not User.objects.filter(username='admin').exists() else print('Usuario admin ya existe') | python manage.py shell

echo.
echo ========================================
echo    Servidor iniciando...
echo ========================================
echo.
echo URL: http://127.0.0.1:8000/
echo Admin: http://127.0.0.1:8000/admin/
echo Usuario: admin
echo Contrasena: admin123
echo.
echo Presiona Ctrl+C para detener el servidor
echo.

python manage.py runserver 127.0.0.1:8000
