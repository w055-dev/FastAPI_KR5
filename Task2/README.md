# Создание виртуального окружения
python -m venv .venv

# Установка зависимостей
pip install -r requirements.txt

# Запуск приложения локально
uvicorn app.main:app --reload

# Запуск тестов
pytest

# Запуск через Docker
docker compose up --build