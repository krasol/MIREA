"""Pydantic-схемы входных и выходных данных."""
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator


class TaskBase(BaseModel):
    # Дополнительные поля игнорируются, как в примере методички.
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=3, max_length=100, description="Название задачи")
    description: Optional[str] = Field(None, max_length=500, description="Описание задачи")
    is_important: bool = Field(..., description="Важность задачи")
    is_urgent: bool = Field(..., description="Срочность задачи")


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_important: Optional[bool] = None
    is_urgent: Optional[bool] = None
    completed: Optional[bool] = None

    @model_validator(mode="after")
    def reject_null_required_fields(self):
        # Пропуск поля допустим, явный null для обязательных полей — нет.
        for name in ("title", "is_important", "is_urgent", "completed"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Поле {name} не может быть null")
        return self


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(..., examples=[1])
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    completed: bool = False
    created_at: datetime
    completed_at: Optional[datetime] = None
