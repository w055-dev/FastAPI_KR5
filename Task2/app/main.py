from fastapi import FastAPI, HTTPException, Header, Query, Depends
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List
import os

app = FastAPI()

# In-memory хранилище
tasks_db: Dict[int, Dict] = {}
current_id = 1

# Модели данных
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=80)
    description: Optional[str] = None
    status: str = Field(..., pattern="^(todo|in_progress|done)$")
    priority: int = Field(..., ge=1, le=5)
    
    @field_validator('status')
    def validate_status(cls, v):
        allowed = ['todo', 'in_progress', 'done']
        if v not in allowed:
            raise ValueError(f'Status must be one of {allowed}')
        return v

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    priority: int
    owner_id: int

class TaskStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(todo|in_progress|done)$")
    
    @field_validator('status')
    def validate_status(cls, v):
        allowed = ['todo', 'in_progress', 'done']
        if v not in allowed:
            raise ValueError(f'Status must be one of {allowed}')
        return v

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "env": os.getenv("APP_ENV", "development")
    }

# Авторизация
def get_owner_id(x_user_id: Optional[str] = Header(None)) -> int:
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="X-User-Id header is required")
    try:
        return int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid X-User-Id format")

@app.post("/tasks", response_model=TaskResponse, status_code=201)
async def create_task(task: TaskCreate, owner_id: int = Depends(get_owner_id)):
    global current_id
    task_id = current_id
    current_id += 1
    
    task_dict = task.model_dump()
    task_dict.update({
        "id": task_id,
        "owner_id": owner_id
    })
    
    tasks_db[task_id] = task_dict
    return TaskResponse(**task_dict)

@app.get("/tasks", response_model=List[TaskResponse])
async def get_tasks(
    owner_id: int = Depends(get_owner_id),
    status: Optional[str] = Query(None, pattern="^(todo|in_progress|done)$"),
    min_priority: Optional[int] = Query(None, ge=1, le=5)
):
    user_tasks = [task for task in tasks_db.values() if task["owner_id"] == owner_id]
    
    if status:
        user_tasks = [task for task in user_tasks if task["status"] == status]
    
    if min_priority:
        user_tasks = [task for task in user_tasks if task["priority"] >= min_priority]
    
    return [TaskResponse(**task) for task in user_tasks]

@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, owner_id: int = Depends(get_owner_id)):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = tasks_db[task_id]
    if task["owner_id"] != owner_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TaskResponse(**task)

@app.patch("/tasks/{task_id}/status", response_model=TaskResponse)
async def update_task_status(
    task_id: int,
    status_update: TaskStatusUpdate,
    owner_id: int = Depends(get_owner_id)
):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = tasks_db[task_id]
    if task["owner_id"] != owner_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task["status"] = status_update.status
    return TaskResponse(**task)

@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int, owner_id: int = Depends(get_owner_id)):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = tasks_db[task_id]
    if task["owner_id"] != owner_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    del tasks_db[task_id]
    return None