"""Проверка настоящего PostgreSQL; никаких фиктивных успешных ответов."""
import asyncio
from sqlalchemy import text
import database
from models import Task
from sqlalchemy import select


async def test_connection() -> int:
    print('Проверка подключения к PostgreSQL через Supabase...')
    try:
        engine = database.configure_engine()
        print('Драйвер:', engine.url.drivername)
        print('Порт:', engine.url.port or 5432)
        async with engine.connect() as conn:
            value = (await conn.execute(text('SELECT 1'))).scalar_one()
            if value != 1:
                raise RuntimeError('SELECT 1 вернул неожиданный результат')
            print('[OK] Подключение успешно! Результат тестового запроса:', value)
            print('[OK] СУБД:', (await conn.execute(text('SELECT version()'))).scalar_one())
        print('Проверка структуры таблицы (миграция должна быть выполнена)...')
        await database.init_db()
        async with database.AsyncSessionLocal() as session:
            tasks = (await session.scalars(select(Task).order_by(Task.id))).all()
            print('[OK] ORM-модель Task: получено записей:', len(tasks))
            for task in tasks:
                print(f'  {task.id:>3} | {task.quadrant} | {task.title} | completed={task.completed} | deadline={task.deadline_at} | days={task.days_until_deadline}')
        if len(tasks) < 8:
            print('[CHECK] Нужно не менее 8 задач. Проверьте исходные задачи в SQL Editor в SQL Editor.')
            return 2
        print('[OK] В таблице не менее 8 задач.')
        print('ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ! База данных готова к работе.')
        return 0
    except Exception as exc:
        # Не печатаем URI, пароль или traceback с параметрами.
        original = getattr(exc, 'orig', exc)
        print('[ERROR] Тип ошибки:', type(exc).__name__, '/', type(original).__name__)
        state = getattr(original, 'sqlstate', None) or getattr(original, 'pgcode', None)
        if state:
            print('SQLSTATE:', state)
        if not database.DATABASE_URL:
            print('DATABASE_URL не задан. Заполните .env.')
        elif isinstance(exc, ModuleNotFoundError):
            print('Не установлена зависимость. Запустите setup.bat.')
        if isinstance(exc, RuntimeError) and 'migration_practice5.sql' in str(exc):
            print('Сначала выполните migration_practice5.sql в SQL Editor.')
        print('Проверьте .env, пароль БД, активность проекта Supabase, сеть и выбранный pooler.')
        print('Для IPv4 и asyncpg используйте Session pooler (5432).')
        return 1
    finally:
        if database.engine is not None:
            await database.close_db()


if __name__ == '__main__':
    raise SystemExit(asyncio.run(test_connection()))
