import pytest
from fastapi.testclient import TestClient
from main import app


def test_get_room_users_empty():
    client = TestClient(app)
    response = client.get("/rooms/empty/users")
    assert response.status_code == 200
    assert response.json() == {
        "room_id": "empty",
        "users": []
    }


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_room_stats():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/stats1?username=user1") as ws1:
        ws1.receive_json()
        
        with client.websocket_connect("/ws/rooms/stats1?username=user2") as ws2:
            ws2.receive_json()
            
            with client.websocket_connect("/ws/rooms/stats2?username=user3") as ws3:
                ws3.receive_json()
                
                response = client.get("/rooms/stats")
                assert response.status_code == 200
                stats = response.json()
                assert stats["stats1"] == 2
                assert stats["stats2"] == 1


def test_room_users_endpoint_with_real_connection():
    client = TestClient(app)

    with client.websocket_connect("/ws/rooms/testroom?username=alice") as ws:
        ws.receive_json()
        
        response = client.get("/rooms/testroom/users")
        assert response.status_code == 200
        assert response.json() == {
            "room_id": "testroom",
            "users": ["alice"]
        }
        
        with client.websocket_connect("/ws/rooms/testroom?username=bob") as ws2:
            ws.receive_json()
            ws2.receive_json()
            
            response = client.get("/rooms/testroom/users")
            assert set(response.json()["users"]) == {"alice", "bob"}