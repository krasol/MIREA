from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_async_session
from models import Task
from schemas import DeadlineResponse

router = APIRouter(prefix='/stats', tags=['statistics'])
DB = Annotated[AsyncSession, Depends(get_async_session)]


@router.get('/', response_model=dict)
async def get_tasks_stats(db: DB):
    quadrant = Task.quadrant
    rows = (await db.execute(select(quadrant, Task.completed, func.count(Task.id))
                             .group_by(quadrant, Task.completed))).all()
    by_quadrant = dict.fromkeys(('Q1', 'Q2', 'Q3', 'Q4'), 0)
    by_status = {'completed': 0, 'pending': 0}
    for key, completed, count in rows:
        by_quadrant[key] += count
        by_status['completed' if completed else 'pending'] += count
    return {'total_tasks': sum(by_status.values()), 'by_quadrant': by_quadrant, 'by_status': by_status}


@router.get('/deadlines', response_model=list[DeadlineResponse])
async def get_deadline_stats(db: DB):
    query = select(Task).where(Task.completed.is_(False)).order_by(Task.deadline_at, Task.id)
    return (await db.scalars(query)).all()
