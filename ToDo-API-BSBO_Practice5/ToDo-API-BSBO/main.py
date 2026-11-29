from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Depends, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from database import init_db, close_db, get_async_session
from routers import tasks, stats


@asynccontextmanager
async def lifespan(app: FastAPI):
    print('Запуск приложения. Инициализация базы данных...')
    try:
        await init_db()
        print('Приложение готово к работе!')
        yield
    finally:
        await close_db()
        print('Остановка приложения.')


app = FastAPI(title='ToDo лист API', description='Матрица Эйзенхауэра и дедлайны',
              version='2.0.0', contact={'name': 'Фан Иван Андреевич'}, lifespan=lifespan)
app.include_router(tasks.router, prefix='/api/v2')
app.include_router(stats.router, prefix='/api/v2')


@app.get('/')
async def read_root():
    return {'message': 'Task Manager API — матрица Эйзенхауэра', 'version': app.version,
            'database': 'PostgreSQL (Supabase)', 'docs': '/docs', 'redoc': '/redoc'}


@app.get('/health')
async def health_check(response: Response, db: Annotated[AsyncSession, Depends(get_async_session)]):
    try:
        await db.execute(text('SELECT 1'))
        return {'status': 'healthy', 'database': 'connected'}
    except Exception:
        response.status_code = 503
        return {'status': 'unhealthy', 'database': 'disconnected'}
