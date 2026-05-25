from typing import Dict, List, Optional
from app.schemas import TaskResponse, TaskStatus

class TaskStorage:
    def __init__(self):
        self._tasks: Dict[int, dict] = {}
        self._current_id: int = 1
    
    def create_task(self, task_data: dict) -> TaskResponse:
        task_id = self._current_id
        self._current_id += 1
        task_dict = {
            "id": task_id,
            **task_data
        }
        self._tasks[task_id] = task_dict
        return TaskResponse(**task_dict)
    
    def get_task(self, task_id: int) -> Optional[TaskResponse]:
        task = self._tasks.get(task_id)
        return TaskResponse(**task) if task else None
    
    def get_user_tasks(self, owner_id: int, status: Optional[TaskStatus] = None, min_priority: Optional[int] = None) -> List[TaskResponse]:
        user_tasks = [
            task for task in self._tasks.values()
            if task["owner_id"] == owner_id
        ]
        
        if status:
            user_tasks = [t for t in user_tasks if t["status"] == status]
        
        if min_priority:
            user_tasks = [t for t in user_tasks if t["priority"] >= min_priority]
        
        return [TaskResponse(**task) for task in user_tasks]
    
    def get_all_tasks(self) -> List[TaskResponse]:
        return [TaskResponse(**task) for task in self._tasks.values()]
    
    def update_task_status(self, task_id: int, status: TaskStatus) -> Optional[TaskResponse]:
        if task_id not in self._tasks:
            return None
        self._tasks[task_id]["status"] = status
        return TaskResponse(**self._tasks[task_id])
    
    def delete_task(self, task_id: int) -> bool:
        if task_id in self._tasks:
            del self._tasks[task_id]
            return True
        return False
    
    def get_stats(self) -> dict:
        tasks = self._tasks.values()
        total = len(tasks)
        by_status = {
            TaskStatus.TODO.value: 0,
            TaskStatus.IN_PROGRESS.value: 0,
            TaskStatus.DONE.value: 0
        }
        
        for task in tasks:
            by_status[task["status"]] += 1
        
        return {
            "total_tasks": total,
            "by_status": by_status
        }
    
    def clear(self):
        self._tasks.clear()
        self._current_id = 1


# Глобальный экземпляр хранилища
storage = TaskStorage()


def get_storage() -> TaskStorage:
    return storage