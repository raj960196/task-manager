# Standard library imports
from typing import Annotated
from uuid import UUID

# Third-party imports
from fastapi import APIRouter, Depends, status

# Local imports
from app.schema.task.request_schema import (
    TaskCreateRequestSchema,
    TaskUpdateRequestSchema,
    TaskQueryParamsSchema,
)
from app.schema.task.response_schema import (
    TaskResponseSchema,
    TaskListResponseSchema,
)
from app.schema.base import BaseResponseSchema
from app.api.task.application.services import TaskAppServices
from app.api.auth.domain.models import User
from app.utils.middleware.auth_middleware import get_current_user
from app.utils.response_handler import ResponseHandler
from app.utils.messages.custom_response_messages import get_response_message
from app.utils.enums import TaskPriority

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskResponseSchema,
)
async def create_task(
    task_data: TaskCreateRequestSchema,
    task_app_service: Annotated[TaskAppServices, Depends(TaskAppServices)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TaskResponseSchema:
    """
    Create a new task.
    """
    result = await task_app_service.create_task(current_user.id, task_data)
    return ResponseHandler.success(
        message=get_response_message("create_success", "Task"),
        data=result,
    )


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=TaskListResponseSchema,
)
async def get_tasks(
    task_app_service: Annotated[TaskAppServices, Depends(TaskAppServices)],
    current_user: Annotated[User, Depends(get_current_user)],
    params: TaskQueryParamsSchema = Depends(),
) -> TaskListResponseSchema:
    """
    Retrieve tasks with filtering, search, and pagination.
    """
    result, total_count = await task_app_service.get_tasks(current_user.id, params)
    return ResponseHandler.success_listing(
        message=get_response_message("detail_success", "Tasks"),
        data=result,
        count=total_count,
    )


@router.get(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponseSchema,
)
async def get_task(
    id: UUID,
    task_app_service: Annotated[TaskAppServices, Depends(TaskAppServices)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TaskResponseSchema:
    """
    Retrieve details of a specific task.
    """
    result = await task_app_service.get_task(current_user.id, id)
    return ResponseHandler.success(
        message=get_response_message("detail_success", "Task"),
        data=result,
    )


@router.patch(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponseSchema,
)
async def update_task(
    id: UUID,
    task_data: TaskUpdateRequestSchema,
    task_app_service: Annotated[TaskAppServices, Depends(TaskAppServices)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TaskResponseSchema:
    """
    Modify details of an existing task.
    """
    result = await task_app_service.update_task(current_user.id, id, task_data)
    return ResponseHandler.success(
        message=get_response_message("update_success", "Task"),
        data=result,
    )


@router.delete(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=BaseResponseSchema,
)
async def delete_task(
    id: UUID,
    task_app_service: Annotated[TaskAppServices, Depends(TaskAppServices)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BaseResponseSchema:
    """
    Permanently delete a task.
    """
    await task_app_service.delete_task(current_user.id, id)
    return ResponseHandler.success(
        message=get_response_message("delete_success", "Task"),
    )
