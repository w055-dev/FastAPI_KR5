import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_users_me_returns_current_user(client, user_headers):
    response = client.get("/users/me", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 10
    assert data["role"] == "user"


def test_users_me_missing_auth_header(client):
    response = client.get("/users/me")
    assert response.status_code == 401
    assert "X-User-Id header is required" in response.text


def test_users_me_missing_role_header(client):
    response = client.get("/users/me", headers={"X-User-Id": "10"})
    assert response.status_code == 401
    assert "X-User-Role header is required" in response.text


def test_users_me_invalid_role(client):
    response = client.get("/users/me", headers={
        "X-User-Id": "10",
        "X-User-Role": "invalid"
    })
    assert response.status_code == 401


def test_admin_stats_denied_for_user(client, user_headers):
    response = client.get("/admin/stats", headers=user_headers)
    assert response.status_code == 403
    assert "Admin access required" in response.text


def test_admin_stats_allowed_for_admin(client, admin_headers):
    user_task = {
        "title": "User Task",
        "description": "Task from user",
        "status": "todo",
        "priority": 3
    }
    admin_task = {
        "title": "Admin Task",
        "description": "Task from admin",
        "status": "done",
        "priority": 5
    }

    client.post("/tasks", json=user_task, headers={"X-User-Id": "10", "X-User-Role": "user"})
    client.post("/tasks", json=admin_task, headers={"X-User-Id": "1", "X-User-Role": "admin"})
    response = client.get("/admin/stats", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 2
    assert data["by_status"]["todo"] == 1
    assert data["by_status"]["done"] == 1


def test_user_cannot_delete_others_task(client, user_headers):
    task_data = {
        "title": "Alice Task",
        "description": "Private task",
        "status": "todo",
        "priority": 3
    }
    create_response = client.post("/tasks", json=task_data, headers={
        "X-User-Id": "10",
        "X-User-Role": "user"
    })
    task_id = create_response.json()["id"]
    response = client.delete(f"/tasks/{task_id}", headers={
        "X-User-Id": "20",
        "X-User-Role": "user"
    })
    assert response.status_code == 404


def test_user_can_delete_own_task(client, user_headers, sample_task):
    create_response = client.post("/tasks", json=sample_task, headers=user_headers)
    task_id = create_response.json()["id"]
    
    response = client.delete(f"/tasks/{task_id}", headers=user_headers)
    assert response.status_code == 204
    
    get_response = client.get(f"/tasks/{task_id}", headers=user_headers)
    assert get_response.status_code == 404


def test_user_cannot_delete_others_task(client, user_headers):
    task_data = {
        "title": "Alice Task",
        "description": "Private task",
        "status": "todo",
        "priority": 3
    }

    create_response = client.post("/tasks", json=task_data, headers={
        "X-User-Id": "10",
        "X-User-Role": "user"
    })

    task_id = create_response.json()["id"]
    response = client.delete(f"/tasks/{task_id}", headers={
        "X-User-Id": "20",
        "X-User-Role": "user"
    })
    
    assert response.status_code == 403
    assert "Not enough permissions" in response.text


def test_admin_can_delete_others_task_via_tasks_endpoint(client, admin_headers, user_headers):
    task_data = {
        "title": "User Task 2",
        "description": "Another task",
        "status": "todo",
        "priority": 3
    }
    create_response = client.post("/tasks", json=task_data, headers=user_headers)
    task_id = create_response.json()["id"]

    response = client.delete(f"/tasks/{task_id}", headers=admin_headers)
    assert response.status_code == 204

    get_response = client.get(f"/tasks/{task_id}", headers=user_headers)
    assert get_response.status_code == 404


def test_create_task_with_auth(client, user_headers, sample_task):
    response = client.post("/tasks", json=sample_task, headers=user_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["owner_id"] == 10
    assert data["title"] == sample_task["title"]


def test_get_tasks_filtered(client, user_headers):
    tasks = [
        {"title": "Task 1", "status": "todo", "priority": 1},
        {"title": "Task 2", "status": "in_progress", "priority": 3},
        {"title": "Task 3", "status": "done", "priority": 5}
    ]
    
    for task in tasks:
        client.post("/tasks", json=task, headers=user_headers)
    
    # Фильтр по статусу todo
    response = client.get("/tasks?status=todo", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "todo"
    
    # Фильтр по минимальному приоритету
    response = client.get("/tasks?min_priority=3", headers=user_headers)
    data = response.json()
    assert len(data) == 2
    assert all(t["priority"] >= 3 for t in data)


def test_update_task_status(client, user_headers, sample_task):
    create_response = client.post("/tasks", json=sample_task, headers=user_headers)
    task_id = create_response.json()["id"]
    
    response = client.patch(
        f"/tasks/{task_id}/status",
        json={"status": "done"},
        headers=user_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_admin_stats_empty(client, admin_headers):
    response = client.get("/admin/stats", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 0
    assert data["by_status"]["todo"] == 0
    assert data["by_status"]["in_progress"] == 0
    assert data["by_status"]["done"] == 0