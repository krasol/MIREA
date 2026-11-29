"""Асинхронное подключение к облачной PostgreSQL (Supabase)."""
import os
from pathlib import Path
from typing import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from models import Base
from sqlalchemy import text
from sqlalchemy.pool import NullPool

load_dotenv(Path(__file__).with_name('.env'))
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()

def connection_settings(value: str):
    if not value or '[YOUR-PASSWORD]' in value or '[PASSWORD]' in value or '[YOUR-DATABASE-PASSWORD]' in value:
        raise ValueError('Заполните DATABASE_URL в .env.')
    url = make_url(value)
    if url.drivername not in ('postgres', 'postgresql', 'postgresql+asyncpg'):
        raise ValueError('Нужна строка подключения PostgreSQL, не HTTP API Supabase.')
    url = url.set(drivername='postgresql+asyncpg')
    if not all((url.host, url.username, url.password, url.database)):
        raise ValueError('В URI не хватает хоста, пользователя, пароля или имени БД.')
    sslmode = url.query.get('sslmode', os.getenv('DB_SSLMODE', 'require'))
    if sslmode not in ('require', 'verify-ca', 'verify-full'):
        raise ValueError('Для облачной БД требуется TLS: require / verify-full.')
    url = url.difference_update_query(['sslmode', 'prepared_statement_cache_size', 'statement_cache_size'])
    return url, {'ssl': sslmode, 'timeout': 15, 'command_timeout': 30,
                 'statement_cache_size': 0, 'prepared_statement_cache_size': 0}


# Отложенная инициализация: можно открыть проект без настроенной .env.
engine = None
AsyncSessionLocal = None


def configure_engine():
    global engine, AsyncSessionLocal
    if engine is None:
        url, connect_args = connection_settings(DATABASE_URL)
        options = {'poolclass': NullPool} if url.port == 6543 else {'pool_size': 2, 'max_overflow': 0}
        engine = create_async_engine(
            url, echo=os.getenv('DB_ECHO', 'false').lower() == 'true',
            hide_parameters=True, pool_pre_ping=True, connect_args=connect_args, **options
        )
        AsyncSessionLocal = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False, autoflush=False, autocommit=False
        )
    return engine


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    configure_engine()
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    async with configure_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # create_all не изменяет уже существующие таблицы.
        columns = set((await conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='tasks'"))).scalars())
        if 'deadline_at' not in columns or {'is_urgent', 'quadrant'} & columns:
            raise RuntimeError('Выполните migration_practice5.sql в Supabase SQL Editor.')
    print('База данных инициализирована!')


async def close_db():
    global engine, AsyncSessionLocal
    if engine is not None:
        await engine.dispose()
    engine = None
    AsyncSessionLocal = None
