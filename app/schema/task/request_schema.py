# Standard library imports
from datetime import datetime
from typing import ClassVar, Optional

# Third-party imports
from fastapi import status
from pydantic import Field, field_validator, ConfigDict

# Local application imports
from app.schema.base import BaseSchema, BaseQueryParams
from app.utils.enums import TaskPriority
from app.utils.custom_exception import CustomException


class TaskCreateRequestSchema(BaseSchema):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(default=None)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    due_date: Optional[datetime] = Field(default=None)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "title": "Complete practical assessment",
                "description": "Implement Task Management API with CLI client in core Python style.",
                "priority": "HIGH",
                "due_date": "2026-08-25T12:00:00Z",
            }
        },
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise CustomException(
                message="Title cannot be empty or whitespace only.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        return stripped

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is not None:
            from datetime import timezone
            if value.tzinfo is None:
                value_utc = value.replace(tzinfo=timezone.utc)
            else:
                value_utc = value.astimezone(timezone.utc)
            if value_utc <= datetime.now(timezone.utc):
                raise ValueError("Due date must be in the future.")
        return value


class TaskUpdateRequestSchema(BaseSchema):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None)
    is_completed: Optional[bool] = Field(default=None)
    priority: Optional[TaskPriority] = Field(default=None)
    due_date: Optional[datetime] = Field(default=None)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "title": "Updated task title",
                "description": "Updated description details.",
                "is_completed": True,
                "priority": "LOW",
                "due_date": "2026-08-26T18:00:00Z",
            }
        },
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            stripped = value.strip()
            if not stripped:
                raise CustomException(
                    message="Title cannot be empty or whitespace only.",
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                )
            return stripped
        return value

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is not None:
            from datetime import timezone
            if value.tzinfo is None:
                value_utc = value.replace(tzinfo=timezone.utc)
            else:
                value_utc = value.astimezone(timezone.utc)
            if value_utc <= datetime.now(timezone.utc):
                raise ValueError("Due date must be in the future.")
        return value


class TaskQueryParamsSchema(BaseQueryParams):
    priority: Optional[TaskPriority] = Field(default=None, description="Filter by priority level")
    is_completed: Optional[bool] = Field(default=None, description="Filter by completion status")

    SEARCH_FIELDS: ClassVar[list[str]] = ["title", "description"]
