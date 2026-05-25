import pytest
from fastapi.testclient import TestClient
from main import app
from room_manager import RoomManager

# Клиент для тестов
@pytest.fixture
def client():
    return TestClient(app)

# Фикстура для RoomManager
@pytest.fixture
def room_manager():
    return RoomManager()

# Автоочистка комнат перед тестами
@pytest.fixture(autouse=True)
def clear_rooms():
    from main import room_manager
    room_manager.rooms.clear()
    yield
    room_manager.rooms.clear()