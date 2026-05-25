from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_admin
from app.storage import get_storage, TaskStorage
from app.schemas import TaskStats, User

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/stats", response_model=TaskStats)
async def get_admin_stats(_: User = Depends(require_admin),storage: TaskStorage = Depends(get_storage)):
    return storage.get_stats()

@router.delete("/tasks/{task_id}", status_code=204)
async def admin_delete_task(task_id: int, _: User = Depends(require_admin), storage: TaskStorage = Depends(get_storage)):
    if not storage.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return None