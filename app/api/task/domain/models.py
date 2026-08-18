# Third-party imports
from sqlalchemy import Column, String, Boolean, DateTime, Enum, ForeignKey, UUID
from sqlalchemy.orm import relationship

# Local imports
from app.utils.base_model import ActivityTrackingBaseModel
from app.utils.enums import TaskPriority


class Task(ActivityTrackingBaseModel):
    __tablename__ = "tasks"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(String, nullable=True)
    is_completed = Column(Boolean, nullable=False, default=False)
    priority = Column(
        Enum(TaskPriority, name="task_priority"),
        nullable=False,
        default=TaskPriority.MEDIUM,
    )
    due_date = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="tasks")
