from typing import Dict
from fastapi import WebSocket


class RoomManager:
    def __init__(self):
        # Структура: {room_id: {username: websocket}}
        self.rooms: Dict[str, Dict[str, WebSocket]] = {}
    
    async def connect(self, room_id: str, username: str, websocket: WebSocket):
        # accept соединение
        await websocket.accept()
        
        # Создание комнаты, если её нет
        if room_id not in self.rooms:
            self.rooms[room_id] = {}
        
        # Сохранение подключение
        self.rooms[room_id][username] = websocket
        
        # Рассылка уведомления о подключении всем в комнате
        await self.broadcast(
            room_id,
            {
                "type": "system",
                "event": "user_joined",
                "room_id": room_id,
                "username": username,
                "users": self.get_users(room_id)
            }
        )
    
    async def disconnect(self, room_id: str, username: str, websocket: WebSocket):
        if room_id in self.rooms:
            # Удаление пользователя из комнаты
            if username in self.rooms[room_id]:
                del self.rooms[room_id][username]
            
            # Пустая комната - удалить
            if not self.rooms[room_id]:
                del self.rooms[room_id]
                return
            
            # Рассылка уведомления об отключении
            await self.broadcast(
                room_id,
                {
                    "type": "system",
                    "event": "user_left",
                    "room_id": room_id,
                    "username": username,
                    "users": self.get_users(room_id)
                }
            )
    
    async def broadcast(self, room_id: str, payload: dict):
        if room_id in self.rooms:
            # Копия списка подключений
            users = list(self.rooms[room_id].items())
            
            for username, websocket in users:
                try:
                    await websocket.send_json(payload)
                except Exception:
                    # Если не удалось отправить - pass
                    pass
    
    def get_users(self, room_id: str) -> list:
        if room_id in self.rooms:
            return list(self.rooms[room_id].keys())
        return []
    
    def get_room_stats(self) -> dict:
        return {
            room_id: len(users)
            for room_id, users in self.rooms.items()
        }