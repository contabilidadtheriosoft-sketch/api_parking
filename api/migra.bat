@echo off
title Ejecutando Check y Migraciones de Django

:: 1. Asegurar que estamos en la ruta del proyecto
cd /d "C:\Users\Desarrollo2\Desktop\proyecto\api"

:: 2. Activar el entorno virtual (ajusta la ruta si tu carpeta .venv está un nivel más arriba)
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else if exist "..\.venv\Scripts\activate.bat" (
    call ..\.venv\Scripts\activate.bat
) else if exist ".env\Scripts\activate.bat" (
    call .env\Scripts\activate.bat
)

echo ==========================================
echo 1. Ejecutando py manage.py check...
echo ==========================================
py manage.py check

:: Si el comando anterior dio error (errorlevel distinto de 0), salta al bloque de error
if %errorlevel% neq 0 goto :error

echo.
echo ==========================================
echo 2. Ejecutando py manage.py makemigrations...
echo ==========================================
py manage.py makemigrations
if %errorlevel% neq 0 goto :error

echo.
echo ==========================================
echo 3. Ejecutando py manage.py migrate...
echo ==========================================
py manage.py migrate
if %errorlevel% neq 0 goto :error

echo.
echo [EXITO] Todo el proceso termino correctamente.
pause
exit /b 0

:error
echo.
echo [ERROR] El proceso se detuvo porque ocurrio un fallo en el paso anterior.
pause
exit /b 1
