"""ToDo API — часть 2. Подключение маршрутов."""
from fastapi import FastAPI
from routers import tasks

app = FastAPI(
    title="ToDo лист API",
    description="API для управления задачами с использованием матрицы Эйзенхауэра",
    version="1.0.0",
    contact={"name": "Фан Иван Андреевич"},
)

app.include_router(tasks.router)


@app.get("/")
async def welcome() -> dict:
    """Информация о сервисе и авторе."""
    return {
        "message": "Привет, студент!",
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "contact": app.contact,
    }


@app.post("/tasks", tags=["tasks"])
async def create_task(task: dict) -> dict:
    """Учебный пример: принимает объект без проверки его полей и не сохраняет его."""
    return {"message": "Запись успешно создана!", "task": task}
