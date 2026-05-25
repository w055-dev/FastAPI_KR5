from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from typing import Optional
from room_manager import RoomManager

app = FastAPI()

room_manager = RoomManager()


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/rooms/{room_id}/users")
async def get_room_users(room_id: str):
    users = room_manager.get_users(room_id)
    return {
        "room_id": room_id,
        "users": users
    }


@app.get("/rooms/stats")
async def get_rooms_stats():
    return room_manager.get_room_stats()


@app.websocket("/ws/rooms/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, username: Optional[str] = Query(None)):
    # Валидация username
    if not username or not username.strip():
        await websocket.close(code=1008, reason="Username is required")
        return
    
    username = username.strip()
    
    # Подключение пользователя
    await room_manager.connect(room_id, username, websocket)
    
    try:
        while True:
            # Получение сообщения от клиента
            data = await websocket.receive_json()
            
            # Проверка типа сообщения
            if data.get("type") == "message":
                text = data.get("text", "")
                
                # Проверка длины сообщения
                if len(text) > 300:
                    await websocket.send_json({
                        "type": "error",
                        "detail": "Message is too long"
                    })
                else:
                    # Рассылка сообщения всем в комнате
                    await room_manager.broadcast(
                        room_id,
                        {
                            "type": "message",
                            "room_id": room_id,
                            "username": username,
                            "text": text
                        }
                    )
            
            elif data.get("type") == "ping":
                # Для проверки соединения
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        # Пользователь отключился
        await room_manager.disconnect(room_id, username, websocket)
    except Exception as e:
        # Обработка других ошибок
        print(f"Error: {e}")
        await room_manager.disconnect(room_id, username, websocket)