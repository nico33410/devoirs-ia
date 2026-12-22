# Devoirs IA - Configuration pytest
# Fixtures partagées pour les tests

import tempfile
import os
from pathlib import Path
from typing import AsyncGenerator, Callable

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


class TestDatabase:
    """Wrapper pour gérer la DB de test."""
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.engine = None
        self.async_session = None
    
    async def setup(self):
        self.engine = create_async_engine(
            f"sqlite+aiosqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.async_session = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
        
        # Override de la dépendance get_session
        async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
            async with self.async_session() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise
                finally:
                    await session.close()
        app.dependency_overrides[get_session] = override_get_session
    
    async def get_session(self) -> AsyncSession:
        return self.async_session()
    
    async def teardown(self):
        app.dependency_overrides.clear()
        await self.engine.dispose()
        try:
            os.unlink(self.db_path)
        except FileNotFoundError:
            pass


@pytest.fixture(scope="function")
async def db_session(temp_db_path: str) -> AsyncGenerator[AsyncSession, None]:
    """Retourne une session DB pour le test courant."""
    test_db = TestDatabase(temp_db_path)
    await test_db.setup()
    
    async with test_db.async_session() as session:
        yield session
    
    await test_db.teardown()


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