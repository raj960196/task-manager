# Standard library imports
from typing import List, Tuple
from uuid import UUID

# Third-party imports
from fastapi import Depends

# Local application imports
from app.api.task.domain.services import TaskDomainServices, TaskDataClass
from app.schema.task.request_schema import (
    TaskCreateRequestSchema,
    TaskUpdateRequestSchema,
    TaskQueryParamsSchema,
)
from app.api.task.domain.models import Task
from app.utils.enums import TaskPriority


class TaskAppServices:
    def __init__(
        self,
        task_domain_services: TaskDomainServices = Depends(TaskDomainServices),
    ) -> None:
        self.task_domain_services = task_domain_services

    async def create_task(
        self,
        user_id: UUID,
        task_data: TaskCreateRequestSchema,
    ) -> Task:
        """
        Create a new task.
        """
        data = TaskDataClass(
            user_id=user_id,
            title=task_data.title,
            description=task_data.description,
            priority=task_data.priority,
            due_date=task_data.due_date,
            is_completed=False,
        )
        task = await self.task_domain_services.create_task(data)
        return task

    async def get_tasks(
        self,
        user_id: UUID,
        query_params: TaskQueryParamsSchema,
    ) -> Tuple[List[Task], int]:
        """
        List tasks with filtering and pagination.
        """
        tasks, total_count = await self.task_domain_services.get_tasks(
            user_id,
            query_params,
        )
        return tasks, total_count

    async def get_task(self, user_id: UUID, task_id: UUID) -> Task:
        """
        Retrieve details of a specific task.
        """
        task = await self.task_domain_services.get_task_by_id(task_id, user_id)
        return task

    async def update_task(
        self,
        user_id: UUID,
        task_id: UUID,
        task_data: TaskUpdateRequestSchema,
    ) -> Task:
        """
        Modify details of an existing task.
        """
        task = await self.task_domain_services.get_task_by_id(task_id, user_id)
        update_data = task_data.model_dump(exclude_unset=True)

        await self.task_domain_services.partial_update_task(task, update_data)
        return task

    async def delete_task(self, user_id: UUID, task_id: UUID) -> None:
        """
        Permanently delete a task.
        """
        task = await self.task_domain_services.get_task_by_id(task_id, user_id)
        await self.task_domain_services.delete_task(task)
