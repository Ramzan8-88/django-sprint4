#!/bin/sh
cd "$(dirname "$0")"
if [ ! -d venv ]; then
    echo "Создаю виртуальное окружение..."
    python3 -m venv venv
    venv/bin/python -m pip install -r requirements.txt
fi
cd blogicum
../venv/bin/python manage.py migrate
(sleep 2; open http://127.0.0.1:8000/admin/ 2>/dev/null || xdg-open http://127.0.0.1:8000/admin/) &
../venv/bin/python manage.py runserver
