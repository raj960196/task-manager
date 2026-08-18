# Standard library imports
from functools import lru_cache

# Third-party imports
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base, DeclarativeBase

# Local application imports
from app.config.settings import app_settings

Base: type[DeclarativeBase] = declarative_base()

ASYNC_DATABASE_URL = app_settings.DB_URL


@lru_cache()
def get_async_engine():
    """
    Gets a SQLAlchemy async engine for SQLite connection.
    """
    return create_async_engine(
        url=ASYNC_DATABASE_URL,
        echo=app_settings.DB_ECHO,
        future=True,
    )


AsyncSessionLocal = sessionmaker(
    bind=get_async_engine(),
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=app_settings.DB_AUTOFLUSH,
    autocommit=app_settings.DB_AUTOCOMMIT,
)


async def get_async_db() -> AsyncSession:
    """
    Asynchronous context manager that yields an AsyncSession object.
    It will yield an AsyncSession object that can be used to interact with the database.
    The session will automatically be committed if no exceptions occur, and rolled back if an exception does occur.
    The session will also be closed when the context manager is exited.

    Yields:
        AsyncSession: An AsyncSession object that can be used to interact with the database.
    Raises:
        Exception: If an exception occurs while using the session, it will be logged and re-raised.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
