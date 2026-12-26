# Devoirs IA - Configuration pytest
# Fixtures partagées pour les tests

import asyncio
import os
import tempfile

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="session")
def temp_db_path() -> str:
    """Crée un fichier DB temporaire pour les tests."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        return f.name


class TestDatabase:
    """Wrapper pour gérer la DB de test."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.engine = None
        self.async_session = None

    def setup(self):
        """Setup synchrone (appelé dans le fixture sync)."""
        self.engine = create_async_engine(
            f"sqlite+aiosqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        # Créer les tables de manière synchrone
        async def _create_tables():
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

        asyncio.run(_create_tables())

        self.async_session = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        # Override de la dépendance FastAPI (les routes utilisent get_db,
        # qui encapsule get_session : overrider get_session n'aurait aucun effet)
        async def override_get_db():
            async with self.async_session() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise
                finally:
                    await session.close()

        app.dependency_overrides[get_db] = override_get_db

    def get_session(self) -> AsyncSession:
        """Retourne une nouvelle session."""
        return self.async_session()

    def teardown(self):
        """Teardown synchrone."""

        async def _dispose():
            app.dependency_overrides.clear()
            await self.engine.dispose()
            try:
                os.unlink(self.db_path)
            except FileNotFoundError:
                pass

        asyncio.run(_dispose())


@pytest.fixture(scope="function")
def db_session(temp_db_path: str):
    """Retourne une factory de session DB pour le test courant (fixture sync)."""
    test_db = TestDatabase(temp_db_path)
    test_db.setup()

    # Retourner une factory qui crée des sessions
    def session_factory():
        return test_db.get_session()

    yield session_factory

    # Teardown
    test_db.teardown()


@pytest.fixture
def test_settings() -> Settings:
    """Settings de test avec variables d'environnement par défaut."""
    return Settings(
        ENVIRONMENT="test",
        LLM_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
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
