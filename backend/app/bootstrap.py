# Devoirs IA - Admin Bootstrap
# Creation automatique du compte admin au premier demarrage

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.config
from app.database import get_session
from app.models.user import User
from app.api.v1.auth import get_password_hash

logger = structlog.get_logger()


async def bootstrap_admin(session: AsyncSession | None = None) -> None:
    """
    Cree le compte administrateur par defaut si aucun n'existe.
    
    Configuration via settings (variables d'environnement) :
    - ADMIN_EMAIL : Email de l'admin
    - ADMIN_PASSWORD : Mot de passe (min 16 caracteres recommande)
    - ADMIN_FULL_NAME : Nom complet (optionnel, defaut: "Administrateur")
    - ADMIN_BOOTSTRAP_DISABLED : true pour desactiver le bootstrap
    
    Args:
        session: Session SQLAlchemy optionnelle (pour les tests).
                 Si None, utilise get_session() (engine global).
    """
    settings = app.config.get_settings()

    # Verifier si bootstrap desactive
    if settings.ADMIN_BOOTSTRAP_DISABLED:
        logger.info("admin_bootstrap_disabled")
        return

    # Recuperer la configuration
    email = settings.ADMIN_EMAIL
    password = settings.ADMIN_PASSWORD
    full_name = settings.ADMIN_FULL_NAME

    if not email or not password:
        logger.warning("admin_bootstrap_skipped", reason="missing_env_vars")
        return

    # Validation mot de passe
    if len(password) < 16:
        logger.warning("admin_bootstrap_weak_password", length=len(password))

    # Executer la logique de bootstrap avec la session fournie ou une nouvelle
    if session is not None:
        await _create_admin_if_needed(session, settings, email, password, full_name)
    else:
        async with get_session() as db:
            await _create_admin_if_needed(db, settings, email, password, full_name)


async def _create_admin_if_needed(
    db: AsyncSession,
    settings,
    email: str,
    password: str,
    full_name: str | None,
) -> None:
    """Logique metier de creation d'admin (utilise la session passee en parametre)."""
    try:
        # Lock optimiste : check + insert atomique
        result = await db.execute(
            select(User)
            .where(User.is_admin == True)
            .with_for_update(nowait=True)
        )
        existing_admin = result.scalar_one_or_none()

        if existing_admin:
            logger.info("admin_already_exists", email=existing_admin.email)
            return

        # Creer l'admin
        admin = User(
            email=email,
            password_hash=get_password_hash(password),
            full_name=full_name,
            is_verified=True,
            is_active=True,
            is_admin=True,
            must_change_password=True,  # Rotation forcee a la 1ere connexion
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)

        # Logs hybrides : structlog (observabilite) + print (visible dans docker logs)
        logger.info("admin_created", email=admin.email, user_id=str(admin.id))
        print(f"Admin cree : {admin.email} (ID: {admin.id})")
        print("   ATTENTION : CHANGEZ LE MOT DE PASSE A LA PREMIERE CONNEXION !")

    except Exception as e:
        logger.error("admin_bootstrap_failed", error=str(e))
        # Ne pas faire echouer le demarrage de l'API
        pass