# Standard library imports
from contextlib import asynccontextmanager

# Third-party imports
from fastapi import FastAPI, status, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

# Local application imports
from app.api.task.routers.task import router as task_router
from app.api.auth.routers.auth import auth_router, user_router
from app.config.settings import app_settings
from app.config.db_connection import get_async_engine, Base
from app.utils.middleware.exception_handler.custom_exception import (
    GlobalExceptionMiddleware,
)
from app.utils.middleware.exception_handler.request_validator import RequestValidator
from app.utils.middleware.rate_limit_middleware import RateLimitMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Automatically create database tables on startup
    async with get_async_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    debug=app_settings.DEBUG,
    title=app_settings.APP_NAME,
    version=app_settings.APP_VERSION,
    redirect_slashes=False,
    root_path=app_settings.APP_PREFIX,
    docs_url="/docs" if app_settings.DEBUG else None,
    redoc_url="/redoc" if app_settings.DEBUG else None,
    lifespan=lifespan,
)

# Global Exception Middleware
app.add_middleware(GlobalExceptionMiddleware)
app.add_middleware(RateLimitMiddleware)


# Pydantic validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """
    Handles request validation exceptions by formatting using RequestValidator.
    """
    user_message = RequestValidator().format_pydantic_errors(exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"success": False, "message": user_message},
    )


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    **app_settings.get_allowed_origin_settings,
)

# Register routers
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(task_router)


@app.get("/health", include_in_schema=False)
async def health_check() -> JSONResponse:
    """
    Health check endpoint.
    """
    return JSONResponse(
        status_code=200,
        content={"status": "ok"},
    )
