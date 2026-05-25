from fastapi import Header, HTTPException, Depends
from typing import Optional
from app.schemas import User, UserRole
from app.storage import get_storage, TaskStorage


async def get_current_user(x_user_id: Optional[str] = Header(None), x_user_role: Optional[str] = Header(None)) -> User:
    if not x_user_id:
        raise HTTPException(
            status_code=401,
            detail="X-User-Id header is required"
        )
    
    if not x_user_role:
        raise HTTPException(
            status_code=401,
            detail="X-User-Role header is required"
        )

    try:
        user_id = int(x_user_id)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid X-User-Id format"
        )

    try:
        role = UserRole(x_user_role.lower())
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid X-User-Role. Must be 'user' or 'admin'"
        )
    
    return User(id=user_id, role=role)

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    return current_user


async def require_owner_or_admin(task_id: int, current_user: User = Depends(get_current_user), storage: TaskStorage = Depends(get_storage)) -> bool:
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if current_user.role == UserRole.ADMIN:
        return True
    
    if task.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    return True