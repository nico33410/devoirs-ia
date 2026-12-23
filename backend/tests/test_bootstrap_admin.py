# Devoirs IA - Tests Admin Bootstrap

import pytest
from sqlalchemy import select

from app.bootstrap import bootstrap_admin
from app.models.user import User
from app.config import Settings


@pytest.mark.asyncio
async def test_bootstrap_creates_admin(db_session, monkeypatch):
    """Test que le bootstrap cree un admin avec les bons flags."""
    # Configurer les variables d'environnement via Settings
    test_settings = Settings(
        ENVIRONMENT="test",
        NVIDIA_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=False,
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    # Override get_settings pour utiliser nos settings de test
    from app.config import get_settings
    get_settings.cache_clear()
    
    import app.config
    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        session = db_session()
        await bootstrap_admin(session)

        # Verifier que l'admin a ete cree
        session2 = db_session()
        result = await session2.execute(select(User).where(User.is_admin == True))
        admin = result.scalar_one_or_none()

        assert admin is not None, "Admin devrait etre cree"
        assert admin.email == "test@admin.com"
        assert admin.is_verified is True
        assert admin.is_active is True
        assert admin.is_admin is True
        assert admin.must_change_password is True
        assert admin.full_name == "Test Admin"
        
        await session.close()
        await session2.close()
    finally:
        app.config.get_settings = original_get_settings


@pytest.mark.asyncio
async def test_bootstrap_idempotent(db_session, monkeypatch):
    """Test que le bootstrap est idempotent (double appel = 1 seul admin)."""
    test_settings = Settings(
        ENVIRONMENT="test",
        NVIDIA_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=False,
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    from app.config import get_settings
    import app.config
    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        session = db_session()
        # Premier appel
        await bootstrap_admin(session)
        
        # Deuxieme appel
        await bootstrap_admin(session)

        # Verifier qu'il n'y a qu'un seul admin
        session2 = db_session()
        result = await session2.execute(select(User).where(User.is_admin == True))
        admins = result.scalars().all()
        assert len(admins) == 1, "Un seul admin devrait exister"
        
        await session.close()
        await session2.close()
    finally:
        app.config.get_settings = original_get_settings


@pytest.mark.asyncio
async def test_bootstrap_disabled(db_session, monkeypatch):
    """Test que le bootstrap est desactive avec ADMIN_BOOTSTRAP_DISABLED=true."""
    test_settings = Settings(
        ENVIRONMENT="test",
        NVIDIA_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=True,  # Desactive
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    from app.config import get_settings
    import app.config
    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        await bootstrap_admin()

        # Verifier qu'aucun admin n'a ete cree
        session = db_session()
        result = await session.execute(select(User).where(User.is_admin == True))
        admin = result.scalar_one_or_none()
        assert admin is None, "Aucun admin ne devrait etre cree quand desactive"
        
        await session.close()
    finally:
        app.config.get_settings = original_get_settings


@pytest.mark.asyncio
async def test_bootstrap_skipped_missing_env(db_session, monkeypatch):
    """Test que le bootstrap est ignore si variables manquantes et bootstrap désactivé."""
    test_settings = Settings(
        ENVIRONMENT="test",
        NVIDIA_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="",  # Manquant
        ADMIN_PASSWORD="",  # Manquant
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=True,  # Bootstrap désactivé -> pas de validation email/password
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    from app.config import get_settings
    import app.config
    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        await bootstrap_admin()

        # Verifier qu'aucun admin n'a ete cree
        session = db_session()
        result = await session.execute(select(User).where(User.is_admin == True))
        admin = result.scalar_one_or_none()
        assert admin is None, "Aucun admin ne devrait etre cree sans config"
        
        await session.close()
    finally:
        app.config.get_settings = original_get_settings