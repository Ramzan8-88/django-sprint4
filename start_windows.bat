@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv (
    echo Создаю виртуальное окружение...
    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
)
cd blogicum
..\venv\Scripts\python manage.py migrate
start "" http://127.0.0.1:8000/admin/
..\venv\Scripts\python manage.py runserver
pause
