from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1)
    completed: bool = False


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    completed: Optional[bool] = None

    def model_post_init(self, __context: object) -> None:
        if self.title is None and self.completed is None:
            raise ValueError("At least one field must be provided for update")


class Todo(TodoBase):
    id: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        json_encoders = {datetime: lambda value: value.isoformat()}
