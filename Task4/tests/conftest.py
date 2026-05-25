import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import storage

@pytest.fixture(autouse=True)
def clear_storage():
    storage.clear()
    yield
    storage.clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def user_headers():
    return {
        "X-User-Id": "10",
        "X-User-Role": "user"
    }


@pytest.fixture
def admin_headers():
    return {
        "X-User-Id": "1",
        "X-User-Role": "admin"
    }


@pytest.fixture
def sample_task():
    return {
        "title": "Test Task",
        "description": "This is a test task",
        "status": "todo",
        "priority": 3
    }