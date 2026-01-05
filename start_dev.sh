#!/bin/bash
# Скрипт для быстрого запуска в режиме разработки (SQLite)

echo "🚀 Запуск приложения в режиме разработки..."

# Проверка виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

# Активация виртуального окружения
echo "🔧 Активация виртуального окружения..."
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo "❌ Ошибка: виртуальное окружение не найдено!"
    exit 1
fi

# Проверка что активация прошла успешно
if ! command -v python &> /dev/null || [ -z "$VIRTUAL_ENV" ]; then
    echo "❌ Ошибка: не удалось активировать виртуальное окружение!"
    exit 1
fi

# Установка зависимостей
if [ ! -f "venv/.installed" ]; then
    echo "📥 Установка зависимостей Python..."
    pip install --upgrade pip
    if [ -f "requirements-dev.txt" ]; then
        pip install -r requirements-dev.txt
    else
        # Пропускаем psycopg2-binary для SQLite
        pip install $(grep -v "psycopg2-binary" requirements.txt) || pip install -r requirements.txt --ignore-installed psycopg2-binary
    fi
    touch venv/.installed
    echo "✅ Зависимости установлены!"
fi

# Проверка что uvicorn установлен
if ! command -v uvicorn &> /dev/null; then
    echo "⚠️  uvicorn не найден, переустанавливаю зависимости..."
    if [ -f "requirements-dev.txt" ]; then
        pip install -r requirements-dev.txt
    else
        pip install $(grep -v "psycopg2-binary" requirements.txt)
    fi
fi

# Инициализация БД если её нет
if [ ! -f "vacation_schedule.db" ]; then
    echo "🗄️  Инициализация базы данных SQLite..."
    python -m backend.init_data
    echo "✅ База данных создана!"
fi

# Запуск backend в фоне
echo "🔙 Запуск Backend на http://localhost:8000..."
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Небольшая задержка для запуска backend
echo "⏳ Ожидание запуска backend..."
sleep 3

# Проверка что backend запустился
if ! curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo "❌ Ошибка: Backend не запустился. Проверьте логи выше."
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi
echo "✅ Backend запущен успешно!"

# Проверка установки frontend зависимостей
if [ ! -d "frontend/node_modules" ]; then
    echo "📦 Установка зависимостей Frontend..."
    cd frontend
    npm install
    cd ..
fi

# Запуск frontend
echo "🎨 Запуск Frontend на http://localhost:5173..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Приложение запущено!"
echo "📱 Frontend: http://localhost:5173"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "⚠️  ВАЖНО: Оба сервера запущены в фоне."
echo "Для остановки используйте:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "Или нажмите Ctrl+C и затем:"
echo "   pkill -f 'uvicorn backend.main:app'"
echo "   pkill -f 'vite'"

# Функция для корректного завершения
cleanup() {
    echo ""
    echo "🛑 Остановка серверов..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    pkill -f 'uvicorn backend.main:app' 2>/dev/null
    pkill -f 'vite' 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Ожидание завершения
wait
