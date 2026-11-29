"""Общее временное хранилище задач (без СУБД)."""
from datetime import datetime
from typing import Any

# Исходные четыре задачи из репозитория преподавателя.
tasks_db: list[dict[str, Any]] = [
    dict(id=1, title="Сдать проект по FastAPI",
         description="Завершить разработку API и написать документацию",
         is_important=True, is_urgent=True, quadrant="Q1", completed=False,
         created_at=datetime.now(), completed_at=None),
    dict(id=2, title="Изучить SQLAlchemy",
         description="Прочитать документацию и попробовать примеры",
         is_important=True, is_urgent=False, quadrant="Q2", completed=False,
         created_at=datetime.now(), completed_at=None),
    dict(id=3, title="Сходить на лекцию", description=None,
         is_important=False, is_urgent=True, quadrant="Q3", completed=False,
         created_at=datetime.now(), completed_at=None),
    dict(id=4, title="Посмотреть сериал", description="Новый сезон любимого сериала",
         is_important=False, is_urgent=False, quadrant="Q4", completed=True,
         created_at=datetime.now(), completed_at=None),
]

QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
