from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import get_current_user
from app.schemas import User
from app.storage import get_storage, TaskStorage

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/me", response_model=User)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/{user_id}", response_model=User)
async def get_user(user_id: int, current_user: User = Depends(get_current_user), storage: TaskStorage = Depends(get_storage)):
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="User not found")
    
    return current_user