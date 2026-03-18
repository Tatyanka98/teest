#!/bin/bash

echo "🌟 Stellar Clicke - Установка и запуск 🌟"

# Создание виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

# Активация виртуального окружения
echo "🔌 Активация виртуального окружения..."
source venv/bin/activate

# Установка зависимостей
echo "📥 Установка зависимостей..."
pip install -r requirements.txt

# Создание папки static если нет
if [ ! -d "static" ]; then
    echo "📁 Создание папки static..."
    mkdir -p static
fi

# Запуск сервера
echo "🚀 Запуск сервера..."
python main.py