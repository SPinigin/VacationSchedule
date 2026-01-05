#!/bin/bash
# Скрипт для запуска backend сервера

# Активируем виртуальное окружение если оно существует
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Запускаем сервер
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
