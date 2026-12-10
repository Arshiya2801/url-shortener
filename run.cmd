@echo off
setlocal
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo Install dependencies first: python -m venv venv
    echo Then run: venv\Scripts\python.exe -m pip install -r requirements.txt
    exit /b 1
)
set DJANGO_SETTINGS_MODULE=UrlShortener.settings_local
venv\Scripts\python.exe manage.py migrate
if errorlevel 1 exit /b 1
venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
