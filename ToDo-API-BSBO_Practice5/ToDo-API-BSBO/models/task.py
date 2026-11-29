"""ORM SQLAlchemy 2.0: deadline and computed Eisenhower fields."""
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import Boolean, Date, DateTime, Integer, String, Text, case, false, func
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


def calculate_quadrant(important: bool, urgent: bool) -> str:
    return ('Q1' if urgent else 'Q2') if important else ('Q3' if urgent else 'Q4')


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = 'tasks'
    __table_args__ = {'schema': 'public'}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str | None] = mapped_column(Text)
    is_important: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    completed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    deadline_at: Mapped[date] = mapped_column(Date)

    @property
    def days_until_deadline(self) -> int:
        return (self.deadline_at - today_utc()).days

    @hybrid_property
    def is_urgent(self) -> bool:
        return self.days_until_deadline <= 3

    @is_urgent.inplace.expression
    @classmethod
    def _urgent_expression(cls):
        return cls.deadline_at <= today_utc() + timedelta(days=3)

    @hybrid_property
    def quadrant(self) -> str:
        return calculate_quadrant(self.is_important, self.is_urgent)

    @quadrant.inplace.expression
    @classmethod
    def _quadrant_expression(cls):
        return case(
            (cls.is_important & cls.is_urgent, 'Q1'),
            (cls.is_important, 'Q2'),
            (cls.is_urgent, 'Q3'),
            else_='Q4',
        )
