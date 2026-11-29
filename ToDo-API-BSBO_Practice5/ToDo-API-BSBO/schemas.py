from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class TaskBase(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool
    deadline_at: date = Field(description='Плановая дата выполнения YYYY-MM-DD (UTC)')


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool | None = None
    deadline_at: date | None = None
    completed: bool | None = None

    @model_validator(mode='after')
    def reject_null_required_fields(self):
        for name in ('title', 'is_important', 'deadline_at', 'completed'):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f'Поле {name} не может быть null')
        return self


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_urgent: bool
    quadrant: Literal['Q1', 'Q2', 'Q3', 'Q4']
    completed: bool
    created_at: datetime
    completed_at: datetime | None = None
    days_until_deadline: int


class DeadlineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    created_at: datetime
    deadline_at: date
    days_until_deadline: int
