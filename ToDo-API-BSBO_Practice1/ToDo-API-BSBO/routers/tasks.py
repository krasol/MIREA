"""Маршруты задач и временное хранилище."""
from datetime import datetime
from typing import Any, Annotated
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/tasks", tags=["tasks"],
                   responses={404: {"description": "Task not found"}})

# Исходные четыре задачи из репозитория преподавателя.
tasks_db: list[dict[str, Any]] = [
    dict(id=1, title="Сдать проект по FastAPI",
         description="Завершить разработку API и написать документацию",
         is_important=True, is_urgent=True, quadrant="Q1", completed=False,
         created_at=datetime.now()),
    dict(id=2, title="Изучить SQLAlchemy",
         description="Прочитать документацию и попробовать примеры",
         is_important=True, is_urgent=False, quadrant="Q2", completed=False,
         created_at=datetime.now()),
    dict(id=3, title="Сходить на лекцию", description=None,
         is_important=False, is_urgent=True, quadrant="Q3", completed=False,
         created_at=datetime.now()),
    dict(id=4, title="Посмотреть сериал", description="Новый сезон любимого сериала",
         is_important=False, is_urgent=False, quadrant="Q4", completed=True,
         created_at=datetime.now()),
]
QUADRANTS = ("Q1", "Q2", "Q3", "Q4")


@router.get("")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(400, "Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")
    filtered_tasks = [task for task in tasks_db if task["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(filtered_tasks), "tasks": filtered_tasks}


# Конкретные маршруты объявлены до /tasks/{task_id}.
@router.get("/stats")
async def get_tasks_stats() -> dict:
    """Один проход по списку; нулевые квадранты также отображаются."""
    by_quadrant = dict.fromkeys(QUADRANTS, 0)
    by_status = {"completed": 0, "pending": 0}
    for task in tasks_db:
        by_quadrant[task["quadrant"]] += 1
        status = "completed" if task["completed"] else "pending"
        by_status[status] += 1
    return {"total_tasks": len(tasks_db), "by_quadrant": by_quadrant,
            "by_status": by_status}


@router.get("/status/{status}")
async def get_tasks_by_status(status: str) -> dict:
    if status not in ("completed", "pending"):
        raise HTTPException(404, "Статус не найден. Используйте: completed, pending")
    completed = status == "completed"
    filtered_tasks = [task for task in tasks_db if task["completed"] == completed]
    return {"status": status, "count": len(filtered_tasks), "tasks": filtered_tasks}


@router.get("/search")
async def search_tasks(q: Annotated[str, Query(min_length=2)]) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(422, "Поисковый запрос должен содержать минимум 2 символа")
    keyword = query.casefold()
    # В таблице методички используется «лекция», в исходной задаче — «лекцию».
    keywords = (keyword, "лекцию") if keyword == "лекция" else (keyword,)
    found = [task for task in tasks_db
             if any(word in task["title"].casefold()
                    or word in (task["description"] or "").casefold()
                    for word in keywords)]
    if not found:
        raise HTTPException(404, "Задачи по запросу не найдены")
    return {"query": query, "count": len(found), "tasks": found}


@router.get("/{task_id}")
async def get_task_by_id(task_id: int) -> dict:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(404, "Задача не найдена")
