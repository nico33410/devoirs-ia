# Devoirs IA - Tests Admin Bootstrap

import pytest
from sqlalchemy import select

from app.api.v1.auth import verify_password
from app.bootstrap import bootstrap_admin
from app.config import Settings
from app.models.user import User


@pytest.mark.asyncio
async def test_bootstrap_creates_admin(db_session, monkeypatch):
    """Test que le bootstrap cree un admin avec les bons flags."""
    # Configurer les variables d'environnement via Settings
    test_settings = Settings(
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
        result = await session2.execute(select(User).where(User.is_admin.is_(True)))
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
        LLM_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=False,
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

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
        result = await session2.execute(select(User).where(User.is_admin.is_(True)))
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
        LLM_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="test@admin.com",
        ADMIN_PASSWORD="TestPassword12345678",
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=True,  # Desactive
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    import app.config

    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        await bootstrap_admin()

        # Verifier qu'aucun admin n'a ete cree
        session = db_session()
        result = await session.execute(select(User).where(User.is_admin.is_(True)))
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
        LLM_API_KEY="test-key",
        JWT_SECRET="test-secret-key-for-testing-only-64-chars-minimum-length-required",
        ADMIN_EMAIL="",  # Manquant
        ADMIN_PASSWORD="",  # Manquant
        ADMIN_FULL_NAME="Test Admin",
        ADMIN_BOOTSTRAP_DISABLED=True,  # Bootstrap désactivé -> pas de validation email/password
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )

    import app.config

    original_get_settings = app.config.get_settings
    app.config.get_settings = lambda: test_settings

    try:
        await bootstrap_admin()

        # Verifier qu'aucun admin n'a ete cree
        session = db_session()
        result = await session.execute(select(User).where(User.is_admin.is_(True)))
        admin = result.scalar_one_or_none()
        assert admin is None, "Aucun admin ne devrait etre cree sans config"

        await session.close()
    finally:
        app.config.get_settings = original_get_settings


# --- Spec §12 (ROADMAP 1.11.7) : mot de passe admin généré ------------------

GENERATED_PASSWORD = "GeneratedPass1234567890"  # 23 caractères — mock déterministe


def _settings(**overrides) -> Settings:
    """Settings de test (structure calquée sur conftest.test_settings)."""
    defaults = dict(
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
    defaults.update(overrides)
    return Settings(**defaults)


@pytest.fixture
def patch_get_settings(monkeypatch):
    """Fixe app.config.get_settings pour le test (restauration auto via monkeypatch)."""
    import app.config

    def _apply(settings: Settings) -> None:
        monkeypatch.setattr(app.config, "get_settings", lambda: settings)

    return _apply


def test_fr15_empty_admin_password_is_valid():
    """FR-15 : ADMIN_PASSWORD='' est valide même avec le bootstrap activé."""
    settings = _settings(ADMIN_PASSWORD="")
    assert settings.ADMIN_PASSWORD == ""


def test_fr15_weak_password_still_rejected():
    """FR-15 : si non vide, la règle « ≥ 16 caractères » s'applique toujours."""
    with pytest.raises(ValueError):
        _settings(ADMIN_PASSWORD="Short1Pass")  # 11 caractères


def test_fr15_blacklist_still_enforced():
    """FR-15 : si non vide, la liste noire des valeurs par défaut s'applique."""
    with pytest.raises(ValueError):
        _settings(ADMIN_PASSWORD="Chang3MeN0w!SecurePassword123")


@pytest.mark.asyncio
async def test_fr12_fr13_generates_password_and_logs_once(
    db_session, monkeypatch, capsys, patch_get_settings
):
    """FR-12/FR-13 : ADMIN_PASSWORD vide → généré (≥ 20 car.) + loggé UNE seule fois."""
    monkeypatch.setattr(
        "app.bootstrap.secrets.token_urlsafe", lambda _n: GENERATED_PASSWORD
    )
    patch_get_settings(_settings(ADMIN_EMAIL="gen@admin.com", ADMIN_PASSWORD=""))

    session = db_session()
    await bootstrap_admin(session)

    # FR-12 : admin créé malgré ADMIN_PASSWORD vide, hash = mot de passe généré
    session2 = db_session()
    result = await session2.execute(select(User).where(User.is_admin.is_(True)))
    admin = result.scalar_one_or_none()
    assert (
        admin is not None
    ), "FR-12 : l'admin devrait être créé alors que ADMIN_PASSWORD est vide"
    assert admin.must_change_password is True
    assert verify_password(GENERATED_PASSWORD, admin.password_hash)

    # FR-13 : le log contient le mot de passe généré + l'email + l'avertissement
    out = capsys.readouterr().out
    assert GENERATED_PASSWORD in out
    assert "gen@admin.com" in out
    assert "UNE SEULE FOIS" in out

    # FR-13 : second appel (admin déjà créé) → pas de re-log du mot de passe
    await bootstrap_admin(session)
    out2 = capsys.readouterr().out
    assert GENERATED_PASSWORD not in out2

    await session.close()
    await session2.close()


@pytest.mark.asyncio
async def test_fr14_provided_password_never_logged(
    db_session, capsys, patch_get_settings
):
    """FR-14 : mot de passe fourni via env → utilisé tel quel, JAMAIS loggué."""
    provided = "ProvidedPass12345678"
    patch_get_settings(_settings(ADMIN_PASSWORD=provided))

    session = db_session()
    await bootstrap_admin(session)

    session2 = db_session()
    result = await session2.execute(select(User).where(User.is_admin.is_(True)))
    admin = result.scalar_one_or_none()
    assert admin is not None
    assert verify_password(provided, admin.password_hash)

    out = capsys.readouterr().out
    assert (
        provided not in out
    ), "FR-14 : le mot de passe fourni via env ne doit jamais être loggué"

    await session.close()
    await session2.close()
