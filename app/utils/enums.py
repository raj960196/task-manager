from enum import Enum


class SortOrder(str, Enum):
    """Enum representing Sort Orders."""

    ASC = "asc"
    DESC = "desc"


class TaskPriority(str, Enum):
    """Enum representing Task Priority Levels."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
