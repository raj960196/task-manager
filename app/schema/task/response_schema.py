# Standard library imports
from datetime import datetime
from typing import List, Optional
from uuid import UUID

# Local application imports
from app.schema.base import BaseSchema, BaseResponseSchema, BaseListingResponseSchema
from app.utils.enums import TaskPriority


class TaskDetailDataSchema(BaseSchema):
    id: UUID
    title: str
    description: Optional[str] = None
    is_completed: bool
    priority: TaskPriority
    due_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class TaskResponseSchema(BaseResponseSchema):
    data: TaskDetailDataSchema


class TaskListResponseSchema(BaseListingResponseSchema):
    data: List[TaskDetailDataSchema]
