import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from main import app
import time


def test_websocket_connect_valid_username():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "system"
        assert data["event"] == "user_joined"
        assert data["username"] == "alice"
        assert data["room_id"] == "python"


def test_websocket_connect_missing_username():
    client = TestClient(app)
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/rooms/python") as websocket:
            pytest.fail("Connection should be rejected")
    
    assert exc_info.value.code == 1008


def test_websocket_connect_empty_username():
    client = TestClient(app)
    
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/rooms/python?username=") as websocket:
            pytest.fail("Connection should be rejected")
    
    assert exc_info.value.code == 1008


def test_websocket_connect_whitespace_username():
    client = TestClient(app)
    
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/rooms/python?username=   ") as websocket:
            pytest.fail("Connection should be rejected")
    
    assert exc_info.value.code == 1008


def test_send_and_receive_message():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        join_msg = websocket.receive_json()
        assert join_msg["type"] == "system"

        websocket.send_json({
            "type": "message",
            "text": "Hello, world!"
        })

        response = websocket.receive_json()
        assert response["type"] == "message"
        assert response["username"] == "alice"
        assert response["text"] == "Hello, world!"
        assert response["room_id"] == "test"


def test_two_clients_same_room():
    client = TestClient(app)

    with client.websocket_connect("/ws/rooms/common?username=alice") as ws1:
        ws1.receive_json()
        
        with client.websocket_connect("/ws/rooms/common?username=bob") as ws2:
            msg1 = ws1.receive_json()
            assert msg1["type"] == "system"
            assert msg1["event"] == "user_joined"
            assert msg1["username"] == "bob"
            msg2 = ws2.receive_json()
            assert msg2["type"] == "system"
            ws1.send_json({
                "type": "message",
                "text": "Hello from alice!"
            })

            response1 = ws1.receive_json()
            response2 = ws2.receive_json()
            assert response1["type"] == "message"
            assert response1["text"] == "Hello from alice!"
            assert response1["username"] == "alice"
            assert response2["type"] == "message"
            assert response2["text"] == "Hello from alice!"
            assert response2["username"] == "alice"

def test_different_rooms_isolation():
    client = TestClient(app)

    with client.websocket_connect("/ws/rooms/room1?username=alice") as ws1:
        ws1.receive_json()  # Системное сообщение

        with client.websocket_connect("/ws/rooms/room2?username=bob") as ws2:
            ws2.receive_json()
            ws2.send_json({
                "type": "message",
                "text": "Secret message for room2"
            })
            with pytest.raises(Exception):
                ws1.receive_json(timeout=1.0)
            
            response = ws2.receive_json()
            assert response["type"] == "message"
            assert response["text"] == "Secret message for room2"


def test_long_message_error():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        websocket.receive_json()
        long_text = "z" * 301
        websocket.send_json({
            "type": "message",
            "text": long_text
        })
        
        error_response = websocket.receive_json()
        assert error_response["type"] == "error"
        assert "too long" in error_response["detail"].lower()


def test_message_exactly_300_chars():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        websocket.receive_json()
        text_300 = "z" * 300
        websocket.send_json({
            "type": "message",
            "text": text_300
        })

        response = websocket.receive_json()
        assert response["type"] == "message"
        assert response["text"] == text_300


def test_user_removed_after_disconnect():
    client = TestClient(app)
    response = client.get("/rooms/python/users")
    assert response.json()["users"] == []
    
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        websocket.receive_json()
        response = client.get("/rooms/python/users")
        assert "alice" in response.json()["users"]
    
    time.sleep(0.2)
    response = client.get("/rooms/python/users")
    assert response.json()["users"] == []


def test_multiple_users_in_room():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/multi2?username=alice") as ws1:
        ws1.receive_json()
        
        with client.websocket_connect("/ws/rooms/multi2?username=bob") as ws2:
            ws1.receive_json()
            ws2.receive_json()

            with client.websocket_connect("/ws/rooms/multi2?username=charlie") as ws3:
                ws1.receive_json()
                ws2.receive_json()
                ws3.receive_json()
                response = client.get("/rooms/multi2/users")
                assert set(response.json()["users"]) == {"alice", "bob", "charlie"}
                ws1.send_json({
                    "type": "message",
                    "text": "Hello everyone!"
                })
                
                msg1 = ws1.receive_json()
                msg2 = ws2.receive_json()
                msg3 = ws3.receive_json()
                assert msg1["type"] == "message"
                assert msg2["type"] == "message"
                assert msg3["type"] == "message"
                assert msg1["text"] == "Hello everyone!"
                assert msg2["text"] == "Hello everyone!"
                assert msg3["text"] == "Hello everyone!"
                assert msg1["username"] == "alice"
                assert msg2["username"] == "alice"
                assert msg3["username"] == "alice"


def test_multiple_messages_sequence():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/rooms/seq?username=alice") as ws1:
        ws1.receive_json()  # Системное сообщение
        
        with client.websocket_connect("/ws/rooms/seq?username=bob") as ws2:
            ws1.receive_json()
            ws2.receive_json()
            messages = ["First", "Second", "Third"]
            for msg_text in messages:
                ws1.send_json({
                    "type": "message",
                    "text": msg_text
                })
                
                resp1 = ws1.receive_json()
                resp2 = ws2.receive_json()
                assert resp1["text"] == msg_text
                assert resp2["text"] == msg_text