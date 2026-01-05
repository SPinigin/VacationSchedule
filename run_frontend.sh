#!/bin/bash
# Скрипт для запуска frontend сервера

cd frontend

# Устанавливаем зависимости если node_modules не существует
if [ ! -d "node_modules" ]; then
    echo "Установка зависимостей..."
    npm install
fi

# Запускаем dev сервер
npm run dev
