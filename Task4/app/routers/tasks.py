from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional, List
from app.schemas import TaskCreate, TaskUpdate, TaskResponse, TaskStatus
from app.dependencies import get_current_user, require_owner_or_admin
from app.storage import get_storage, TaskStorage
from app.schemas import User

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(task: TaskCreate, current_user: User = Depends(get_current_user), storage: TaskStorage = Depends(get_storage)):
    task_data = task.model_dump()
    task_data["owner_id"] = current_user.id
    return storage.create_task(task_data)


@router.get("/", response_model=List[TaskResponse])
async def get_tasks(current_user: User = Depends(get_current_user), 
                    storage: TaskStorage = Depends(get_storage), 
                    status: Optional[TaskStatus] = Query(None),
                    min_priority: Optional[int] = Query(None, ge=1, le=5)):
    return storage.get_user_tasks(
        owner_id=current_user.id,
        status=status,
        min_priority=min_priority
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, current_user: User = Depends(get_current_user), 
                   storage: TaskStorage = Depends(get_storage)):
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task


@router.patch("/{task_id}/status", response_model=TaskResponse)
async def update_task_status(task_id: int, status_update: TaskUpdate, 
                            current_user: User = Depends(get_current_user), 
                            storage: TaskStorage = Depends(get_storage)):
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=404, detail="Task not found")
    
    updated = storage.update_task_status(task_id, status_update.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return updated


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: int, _: bool = Depends(require_owner_or_admin),
                      storage: TaskStorage = Depends(get_storage)):
    storage.delete_task(task_id)
    return None