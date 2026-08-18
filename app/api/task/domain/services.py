# Standard library imports
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Annotated, List, Optional, Tuple
from uuid import UUID

# Third-party imports
from dataclass_type_validator import dataclass_validate
from fastapi import Depends, status
from sqlalchemy import exc, select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

# Local application imports
from app.api.task.domain.models import Task
from app.config.db_connection import get_async_db
from app.utils.custom_exception import CustomException
from app.utils.messages.custom_response_messages import get_response_message
from app.config.logger import logger
from app.schema.task.request_schema import TaskQueryParamsSchema
from app.utils.enums import SortOrder, TaskPriority


@dataclass_validate(before_post_init=True)
@dataclass(frozen=True)
class TaskDataClass:
    user_id: UUID
    title: str
    description: Optional[str] = None
    is_completed: bool = False
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None


class TaskFactory:
    @staticmethod
    def build_entity(task_data: TaskDataClass) -> Task:
        task_dict = asdict(task_data)
        return Task(**task_dict)


class TaskDomainServices:
    def __init__(
        self, db_session: Annotated[AsyncSession, Depends(get_async_db)]
    ) -> None:
        self.db_session = db_session

    def get_factory(self) -> type[TaskFactory]:
        """
        Get the Task factory instance.
        """
        return TaskFactory

    async def create_task(self, task_data: TaskDataClass) -> Task:
        """
        Create a new task in the database.
        """
        try:
            task = self.get_factory().build_entity(task_data)
            self.db_session.add(task)
            await self.db_session.commit()
            await self.db_session.refresh(task)
            return task
        except exc.SQLAlchemyError as sqe:
            await self.db_session.rollback()
            logger.error("SQLAlchemy Error while creating task: %s", sqe)
            raise sqe

    async def get_tasks(
        self,
        user_id: UUID,
        query_params: TaskQueryParamsSchema,
    ) -> Tuple[List[Task], int]:
        """
        Retrieve tasks matching specific filters, with pagination.
        """
        filters = set()
        filters.add(Task.user_id == user_id)

        if query_params.search:
            search_pattern = f"%{query_params.search}%"
            filters.add(
                or_(
                    Task.title.ilike(search_pattern),
                    Task.description.ilike(search_pattern),
                )
            )

        if query_params.priority is not None:
            filters.add(Task.priority == query_params.priority)

        if query_params.is_completed is not None:
            filters.add(Task.is_completed == query_params.is_completed)

        base_query = (
            select(Task, func.count().over().label("total_count"))
            .where(*filters)
        )

        order_by = (
            Task.created_at.asc()
            if query_params.sort_order == SortOrder.ASC
            else Task.created_at.desc()
        )

        # Apply pagination and order
        paginated_query = (
            base_query.order_by(order_by)
            .offset((query_params.page - 1) * query_params.limit)
            .limit(query_params.limit)
        )
        result = await self.db_session.execute(paginated_query)
        rows = result.all()

        if not rows:
            return [], 0

        tasks = [row[0] for row in rows]
        total_count = int(rows[0].total_count)
        return tasks, total_count

    async def get_task_by_id(self, task_id: UUID, user_id: UUID) -> Optional[Task]:
        """
        Get task by ID.
        """
        query = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        result = await self.db_session.execute(query)
        task = result.scalars().first()
        if not task:
            raise CustomException(
                message=get_response_message("not_found", "Task"),
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return task

    async def partial_update_task(
        self, task: Task, update_dict: dict
    ) -> None:
        """
        Update an existing task.
        """
        try:
            for key, value in update_dict.items():
                setattr(task, key, value)
            await self.db_session.commit()
            await self.db_session.refresh(task)
            return None
        except exc.SQLAlchemyError as sqe:
            await self.db_session.rollback()
            logger.error("SQLAlchemy Error while updating task: %s", sqe)
            raise sqe
        except Exception as e:
            await self.db_session.rollback()
            logger.error("General Exception while updating task: %s", e)
            raise e

    async def delete_task(self, task: Task) -> None:
        """
        Delete a task from the database.
        """
        try:
            await self.db_session.delete(task)
            await self.db_session.commit()
        except exc.SQLAlchemyError as sqe:
            await self.db_session.rollback()
            logger.error("SQLAlchemy Error while deleting task: %s", sqe)
            raise sqe
