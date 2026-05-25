import pytest
from fastapi.testclient import TestClient
from app.main import app, tasks_db

def test_create_task_success(client, auth_headers, sample_task):
    response = client.post("/tasks", json=sample_task, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == sample_task["title"]
    assert data["description"] == sample_task["description"]
    assert data["status"] == sample_task["status"]
    assert data["priority"] == sample_task["priority"]
    assert data["owner_id"] == 10

def test_create_task_invalid_title_length(client, auth_headers):
    task_data = {
        "title": "ab",  # меньше 3 символов
        "description": "Test",
        "status": "todo",
        "priority": 3
    }
    response = client.post("/tasks", json=task_data, headers=auth_headers)
    assert response.status_code == 422
    
    # Проверка, что задача не была создана
    assert len(tasks_db) == 0

def test_create_task_missing_auth_header(client, sample_task):
    response = client.post("/tasks", json=sample_task)
    assert response.status_code == 401
    assert "X-User-Id header is required" in response.text
    
    # Проверка, что задача не была создана
    assert len(tasks_db) == 0

def test_create_task_invalid_auth_header(client, sample_task):
    response = client.post("/tasks", json=sample_task, headers={"X-User-Id": "invalid"})
    assert response.status_code == 401
    assert "Invalid X-User-Id format" in response.text
    
    # Проверка, что задача не была создана
    assert len(tasks_db) == 0

def test_user_sees_only_their_tasks(client):
    task1 = {
        "title": "User 10 Task 1",
        "description": "First task for user 10",
        "status": "todo",
        "priority": 3
    }
    task2 = {
        "title": "User 10 Task 2",
        "description": "Second task for user 10",
        "status": "done",
        "priority": 5
    }
    task3 = {
        "title": "User 20 Task",
        "description": "Task for user 20",
        "status": "in_progress",
        "priority": 2
    }
    
    client.post("/tasks", json=task1, headers={"X-User-Id": "10"})
    client.post("/tasks", json=task2, headers={"X-User-Id": "10"})
    client.post("/tasks", json=task3, headers={"X-User-Id": "20"})
    
    # Задачи пользователя 10
    response = client.get("/tasks", headers={"X-User-Id": "10"})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 2
    for task in tasks:
        assert task["owner_id"] == 10
        assert task["title"].startswith("User 10")
    
    # Задачи пользователя 20
    response = client.get("/tasks", headers={"X-User-Id": "20"})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["owner_id"] == 20

def test_filter_tasks_by_status(client, auth_headers):
    tasks = [
        {"title": "Todo Task", "status": "todo", "priority": 1},
        {"title": "In Progress Task", "status": "in_progress", "priority": 2},
        {"title": "Done Task", "status": "done", "priority": 3}
    ]
    
    for task in tasks:
        client.post("/tasks", json=task, headers=auth_headers)
    
    # Фильтр по статусу todo
    response = client.get("/tasks?status=todo", headers=auth_headers)
    assert response.status_code == 200
    filtered_tasks = response.json()
    assert len(filtered_tasks) == 1
    assert filtered_tasks[0]["status"] == "todo"
    assert filtered_tasks[0]["title"] == "Todo Task"

def test_filter_tasks_by_min_priority(client, auth_headers):
    tasks = [
        {"title": "Priority 1", "status": "todo", "priority": 1},
        {"title": "Priority 3", "status": "todo", "priority": 3},
        {"title": "Priority 5", "status": "todo", "priority": 5}
    ]
    
    for task in tasks:
        client.post("/tasks", json=task, headers=auth_headers)
    
    # Фильтр по min_priority=3
    response = client.get("/tasks?min_priority=3", headers=auth_headers)
    assert response.status_code == 200
    filtered_tasks = response.json()
    assert len(filtered_tasks) == 2
    priorities = [task["priority"] for task in filtered_tasks]
    assert all(p >= 3 for p in priorities)
    assert 3 in priorities
    assert 5 in priorities

def test_filter_tasks_by_both_status_and_priority(client, auth_headers):
    tasks = [
        {"title": "Todo Low", "status": "todo", "priority": 2},
        {"title": "Todo High", "status": "todo", "priority": 4},
        {"title": "Done High", "status": "done", "priority": 4}
    ]
    
    for task in tasks:
        client.post("/tasks", json=task, headers=auth_headers)
    
    response = client.get("/tasks?status=todo&min_priority=3", headers=auth_headers)
    assert response.status_code == 200
    filtered_tasks = response.json()
    assert len(filtered_tasks) == 1
    assert filtered_tasks[0]["title"] == "Todo High"

def test_update_task_status_success(client, auth_headers, sample_task):
    create_response = client.post("/tasks", json=sample_task, headers=auth_headers)
    task_id = create_response.json()["id"]
    assert create_response.json()["status"] == "todo"
    
    update_data = {"status": "done"}
    response = client.patch(f"/tasks/{task_id}/status", json=update_data, headers=auth_headers)
    
    assert response.status_code == 200
    updated_task = response.json()
    assert updated_task["status"] == "done"
    assert updated_task["id"] == task_id
    assert updated_task["title"] == sample_task["title"]

def test_update_task_status_not_found(client,  auth_headers):
    update_data = {"status": "done"}
    response = client.patch("/tasks/999/status", json=update_data, headers=auth_headers)
    assert response.status_code == 404

def test_access_others_task_returns_404(client):
    # Пользователь 10 создает задачу
    task_data = {
        "title": "User 10 Task",
        "description": "Private task",
        "status": "todo",
        "priority": 3
    }
    create_response = client.post("/tasks", json=task_data, headers={"X-User-Id": "10"})
    task_id = create_response.json()["id"]
    
    # Пользователь 20 пытается получить эту задачу
    response = client.get(f"/tasks/{task_id}", headers={"X-User-Id": "20"})
    assert response.status_code == 404
    
    # Пользователь 20 пытается обновить статус
    update_response = client.patch(f"/tasks/{task_id}/status", 
                                   json={"status": "done"}, 
                                   headers={"X-User-Id": "20"})
    assert update_response.status_code == 404
    
    # Пользователь 20 пытается удалить задачу
    delete_response = client.delete(f"/tasks/{task_id}", headers={"X-User-Id": "20"})
    assert delete_response.status_code == 404

def test_delete_task_success(client,  auth_headers, sample_task):
    create_response = client.post("/tasks", json=sample_task, headers=auth_headers)
    task_id = create_response.json()["id"]
    
    # Проверка, что задача существует
    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 200
    
    # Удаление задачч
    delete_response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert delete_response.status_code == 204
    
    # Проверка, что задача больше не существует
    get_after_delete = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_after_delete.status_code == 404

def test_delete_nonexistent_task(client,  auth_headers):
    response = client.delete("/tasks/999", headers=auth_headers)
    assert response.status_code == 404

def test_create_task_invalid_status(client,  auth_headers):
    task_data = {
        "title": "Invalid Task",
        "description": "Test",
        "status": "invalid_status",
        "priority": 3
    }
    response = client.post("/tasks", json=task_data, headers=auth_headers)
    assert response.status_code == 422

def test_create_task_invalid_priority(client,  auth_headers):
    task_data = {
        "title": "Invalid Priority Task",
        "description": "Test",
        "status": "todo",
        "priority": 10  # больше 5
    }
    response = client.post("/tasks", json=task_data, headers=auth_headers)
    assert response.status_code == 422

def test_empty_tasks_list(client,  auth_headers):
    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []