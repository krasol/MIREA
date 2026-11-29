from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_async_session
from models import Task
from schemas import TaskCreate, TaskUpdate, TaskResponse

router = APIRouter(prefix='/tasks', tags=['tasks'])
DB = Annotated[AsyncSession, Depends(get_async_session)]


async def find_task(task_id: int, db: AsyncSession, *, lock: bool = False) -> Task:
    query = select(Task).where(Task.id == task_id)
    if lock:
        query = query.with_for_update()
    task = (await db.execute(query)).scalar_one_or_none()
    if task is None:
        raise HTTPException(404, 'Задача не найдена')
    return task


@router.get('', response_model=list[TaskResponse])
async def get_all_tasks(db: DB):
    return (await db.scalars(select(Task).order_by(Task.id))).all()


@router.get('/quadrant/{quadrant}', response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: DB):
    if quadrant not in ('Q1', 'Q2', 'Q3', 'Q4'):
        raise HTTPException(400, 'Неверный квадрант. Используйте Q1, Q2, Q3, Q4')
    return (await db.scalars(select(Task).where(Task.quadrant == quadrant).order_by(Task.id))).all()


@router.get('/search', response_model=list[TaskResponse])
async def search_tasks(q: Annotated[str, Query(min_length=2)], db: DB):
    q = q.strip()
    if len(q) < 2:
        raise HTTPException(422, 'Минимум 2 символа')
    # Экранирование специальных символов LIKE: поиск буквальной подстроки.
    keyword = '%' + q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
    query = select(Task).where(or_(Task.title.ilike(keyword, escape='\\'),
                                   Task.description.ilike(keyword, escape='\\'))).order_by(Task.id)
    tasks = (await db.scalars(query)).all()
    if not tasks:
        raise HTTPException(404, 'По данному запросу ничего не найдено')
    return tasks


@router.get('/status/{status}', response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: DB):
    if status not in ('completed', 'pending'):
        raise HTTPException(404, 'Недопустимый статус. Используйте completed или pending')
    return (await db.scalars(select(Task).where(Task.completed == (status == 'completed')).order_by(Task.id))).all()


@router.get('/{task_id}', response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: DB):
    return await find_task(task_id, db)


@router.post('/', response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: DB):
    new_task = Task(**task.model_dump(), completed=False)
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task


def mark_completed(task: Task, completed: bool):
    if completed and task.completed_at is None:
        task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    elif not completed:
        task.completed_at = None
    task.completed = completed


@router.put('/{task_id}', response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: DB):
    task = await find_task(task_id, db, lock=True)
    data = task_update.model_dump(exclude_unset=True)
    if 'completed' in data:
        mark_completed(task, data.pop('completed'))
    for field, value in data.items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    return task


@router.delete('/{task_id}', status_code=status.HTTP_200_OK)
async def delete_task(task_id: int, db: DB):
    task = await find_task(task_id, db, lock=True)
    result = {'message': 'Задача успешно удалена', 'id': task.id, 'title': task.title}
    await db.delete(task)
    await db.commit()
    return result


@router.patch('/{task_id}/complete', response_model=TaskResponse)
async def complete_task(task_id: int, db: DB):
    task = await find_task(task_id, db, lock=True)
    mark_completed(task, True)
    await db.commit()
    await db.refresh(task)
    return task
