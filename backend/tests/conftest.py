# Devoirs IA - Configuration pytest
# Fixtures partagées pour les tests

import tempfile
import os
from pathlib import Path
from typing import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.database import Base, get_session
from app.main import app


@pytest.fixture(scope="session")
def temp_db_path() -> str:
    """Crée un fichier DB temporaire pour les tests."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        return f.name


@pytest.fixture(scope="function")
async def temp_db(temp_db_path: str) -> AsyncGenerator[async_sessionmaker, None]:
    """
    Crée une base de données SQLite temporaire pour chaque test.
    Utilise un fichier physique (pas :memory:) pour supporter les transactions.
    """
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{temp_db_path}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Créer les tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    # Override de la dépendance get_session
    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app.dependency_overrides[get_session] = override_get_session

    yield async_session

    # Cleanup
    app.dependency_overrides.clear()
    await engine.dispose()
    try:
        os.unlink(temp_db_path)
    except FileNotFoundError:
        pass


@pytest.fixture(scope="function")
async def db_session(temp_db) -> AsyncGenerator[AsyncSession, None]:
    """Retourne une session DB pour le test courant."""
    async with temp_db() as session:
        yield session


@pytest.fixture
def test_settings() -> Settings:
    """Settings de test avec variables d'environnement par défaut."""
    return Settings(
        ENVIRONMENT="test",
        NVIDIA_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-32-chars-min",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=False,
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )


@pytest.fixture(autouse=True)
def reset_singleton_settings():
    """Remet à zéro le cache lru_cache de get_settings entre les tests."""
    from app.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()