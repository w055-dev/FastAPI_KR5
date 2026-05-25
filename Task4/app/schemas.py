from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List
from enum import Enum

class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


class User(BaseModel):
    id: int
    role: UserRole

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=80)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: int = Field(..., ge=1, le=5)


class TaskUpdate(BaseModel):
    status: TaskStatus


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: int
    owner_id: int


class TaskStats(BaseModel):
    total_tasks: int
    by_status: Dict[str, int]