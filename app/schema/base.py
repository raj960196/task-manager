from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field
from app.utils.enums import SortOrder


class BaseSchema(BaseModel):
    """Base schema class."""

    model_config = ConfigDict(
        extra="forbid",
        from_attributes=True,
        str_strip_whitespace=True,
    )


class BaseResponseSchema(BaseSchema):
    """Base response schema."""

    success: bool = True
    message: str
    data: Any = None


class BaseListingResponseSchema(BaseResponseSchema):
    """Base response schema for listings."""

    count: int


class BaseQueryParams(BaseModel):
    """Base query parameters."""

    search: Optional[str] = Field(
        default=None, description="Search term to filter the data"
    )
    page: int = Field(default=1, ge=1, description="Page number (starts from 1)")
    limit: int = Field(
        default=10, le=50, ge=1, description="Number of records per page (max 50)"
    )
    sort_order: Optional[SortOrder] = Field(
        default=SortOrder.DESC,
        description="Sort order: 'asc' or 'desc', default is 'desc'",
    )

    def __init_subclass__(cls, **kwargs):
        """
        Initialize subclass with search fields.
        """
        super().__init_subclass__(**kwargs)
        if hasattr(cls, "SEARCH_FIELDS"):
            search_fields = getattr(cls, "SEARCH_FIELDS")
            if search_fields:
                if len(search_fields) > 1:
                    formatted_fields = (
                        ", ".join(search_fields[:-1]) + f" or {search_fields[-1]}"
                    )
                else:
                    formatted_fields = search_fields[0]

                cls.model_fields["search"].description = (
                    f"Search term to filter by {formatted_fields}"
                )
