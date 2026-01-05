#!/bin/bash
# Скрипт для первоначальной настройки проекта

echo "🔧 Настройка проекта..."

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден! Установите Python 3.12+"
    exit 1
fi

echo "✅ Python найден: $(python3 --version)"

# Создание виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
    echo "✅ Виртуальное окружение создано"
else
    echo "✅ Виртуальное окружение уже существует"
fi

# Активация виртуального окружения
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Обновление pip
echo "📥 Обновление pip..."
pip install --upgrade pip

# Установка зависимостей (без psycopg2-binary для SQLite)
echo "📦 Установка зависимостей Python..."
if [ -f "requirements-dev.txt" ]; then
    pip install -r requirements-dev.txt
else
    # Если requirements-dev.txt нет, используем requirements.txt но пропускаем psycopg2-binary
    pip install -r requirements.txt || pip install $(grep -v "psycopg2-binary" requirements.txt)
fi

# Проверка установки
echo "🔍 Проверка установки..."
if command -v uvicorn &> /dev/null; then
    echo "✅ uvicorn установлен"
else
    echo "❌ Ошибка: uvicorn не установлен!"
    exit 1
fi

# Инициализация базы данных
if [ ! -f "vacation_schedule.db" ]; then
    echo "🗄️  Инициализация базы данных SQLite..."
    python -m backend.init_data
    echo "✅ База данных создана!"
else
    echo "✅ База данных уже существует"
fi

# Установка frontend зависимостей
if [ ! -d "frontend/node_modules" ]; then
    echo "📦 Установка зависимостей Frontend..."
    cd frontend
    npm install
    cd ..
    echo "✅ Frontend зависимости установлены"
else
    echo "✅ Frontend зависимости уже установлены"
fi

echo ""
echo "✅ Настройка завершена!"
echo ""
echo "Теперь вы можете запустить приложение:"
echo "  ./start_dev.sh"
echo ""
echo "Или вручную:"
echo "  source venv/bin/activate"
echo "  uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
