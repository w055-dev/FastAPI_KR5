import pytest
from fastapi.testclient import TestClient
from app.main import app, tasks_db
import app.main as main_app

# Фикстура для создания тестового клиента
@pytest.fixture
def client():
    return TestClient(app)

# Фикстура для очистки базы данных перед каждым тестом
@pytest.fixture(autouse=True) # Чтобы в тестах не прописывать
def clear_db():
    # Очиcтка перед тестом
    tasks_db.clear()
    main_app.current_id = 1
    yield
     # Очистка после теста (на всякий случай)
    tasks_db.clear()
    main_app.current_id = 1

# Фикстура с заголовками авторизации
@pytest.fixture
def auth_headers():
    return {"X-User-Id": "10"}

# Фикстура с примером задачи
@pytest.fixture
def sample_task():
    return {
        "title": "Test Task",
        "description": "This is a test task",
        "status": "todo",
        "priority": 3
    }