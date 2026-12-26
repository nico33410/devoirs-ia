# Devoirs IA - Configuration base de données
# SQLAlchemy 2.0 async + Alembic migrations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    """Base pour tous les modèles"""

    pass


# Engine async
engine_kwargs = dict(
    echo=settings.DATABASE_ECHO,
    pool_pre_ping=True,
    pool_recycle=3600,
)
# pool_size/max_overflow ne sont valables que pour PostgreSQL (pas SQLite)
if "postgresql" in settings.DATABASE_URL:
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20

engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs,
)

# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def init_db() -> None:
    """Initialise la base de données (crée les tables si needed)"""
    # Import models pour qu'ils soient enregistrés
    from app.models import (  # noqa: F401
        alert,
        child,
        interaction,
        progression,
        session,
        user,
    )

    async with engine.begin() as conn:
        # En production, utiliser Alembic migrations
        # Pour le MVP, créer les tables si elles n'existent pas
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Ferme les connexions"""
    await engine.dispose()


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency pour obtenir une session DB"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Dependency pour FastAPI
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with get_session() as session:
        yield session
