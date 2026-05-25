from fastapi import FastAPI
from app.routers import tasks, users, admin
from app.storage import storage

app = FastAPI()

app.include_router(tasks.router)
app.include_router(users.router)
app.include_router(admin.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


def clear_storage():
    storage.clear()