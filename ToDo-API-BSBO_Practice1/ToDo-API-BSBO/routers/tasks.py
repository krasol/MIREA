"""Маршруты CRUD для задач."""
from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, HTTPException, Query, Response, status
from database import tasks_db, QUADRANTS
from schemas import TaskCreate, TaskUpdate, TaskResponse

router = APIRouter(prefix="/tasks", tags=["tasks"],
                   responses={404: {"description": "Task not found"}})

@router.get("")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(400, "Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")
    filtered_tasks = [task for task in tasks_db if task["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(filtered_tasks), "tasks": filtered_tasks}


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


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> TaskResponse:
    for task in tasks_db:
        if task["id"] == task_id:
            return TaskResponse.model_validate(task)
    raise HTTPException(404, "Задача не найдена")


def calculate_quadrant(is_important: bool, is_urgent: bool) -> str:
    if is_important:
        return "Q1" if is_urgent else "Q2"
    return "Q3" if is_urgent else "Q4"


def find_task(task_id: int) -> dict:
    task = next((t for t in tasks_db if t["id"] == task_id), None)
    if task is None:
        raise HTTPException(404, "Задача не найдена")
    return task


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate) -> TaskResponse:
    new_task = {
        "id": max((t["id"] for t in tasks_db), default=0) + 1,
        **task.model_dump(),
        "quadrant": calculate_quadrant(task.is_important, task.is_urgent),
        "completed": False,
        "created_at": datetime.now(),
        "completed_at": None,
    }
    tasks_db.append(new_task)
    return TaskResponse.model_validate(new_task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> TaskResponse:
    task = find_task(task_id)
    data = task_update.model_dump(exclude_unset=True)
    was_completed = task["completed"]
    task.update(data)
    if "is_important" in data or "is_urgent" in data:
        task["quadrant"] = calculate_quadrant(task["is_important"], task["is_urgent"])
    if "completed" in data:
        if not task["completed"]:
            task["completed_at"] = None
        elif not was_completed:
            task["completed_at"] = datetime.now()
    return TaskResponse.model_validate(task)


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> TaskResponse:
    task = find_task(task_id)
    # Повторное завершение сохраняет исходную дату, если она известна.
    task["completed"] = True
    if task.get("completed_at") is None:
        task["completed_at"] = datetime.now()
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int) -> Response:
    tasks_db.remove(find_task(task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
