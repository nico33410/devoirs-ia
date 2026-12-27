# Devoirs IA - Admin Bootstrap
# Creation automatique du compte admin au premier demarrage

import secrets

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.config
from app.api.v1.auth import get_password_hash
from app.database import get_session
from app.models.user import User

logger = structlog.get_logger()


async def bootstrap_admin(session: AsyncSession | None = None) -> None:
    """
    Cree le compte administrateur par defaut si aucun n'existe.

    Configuration via settings (variables d'environnement) :
    - ADMIN_EMAIL : Email de l'admin
    - ADMIN_PASSWORD : Mot de passe (OPTIONNEL — spec §12 : si vide, un mot de
      passe fort aléatoire est généré et affiché UNE SEULE FOIS dans les logs)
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

    if not email:
        logger.warning("admin_bootstrap_skipped", reason="missing_email")
        return

    # Spec §12 (FR-12) : ADMIN_PASSWORD vide → générer un mot de passe fort
    # aléatoire (secrets.token_urlsafe(16) = 22 caractères) au lieu de sauter
    # la création. FR-14 : le mot de passe fourni via env n'est JAMAIS loggé ;
    # seul le mot de passe généré est affiché une seule fois (FR-13).
    generated_password: str | None = None
    if not password:
        generated_password = secrets.token_urlsafe(16)
        password = generated_password

    # Validation mot de passe (fourni via env ; le généré est fort par construction)
    if len(password) < 16:
        logger.warning("admin_bootstrap_weak_password", length=len(password))

    # Executer la logique de bootstrap avec la session fournie ou une nouvelle
    if session is not None:
        await _create_admin_if_needed(
            session, settings, email, password, full_name, generated_password
        )
    else:
        async with get_session() as db:
            await _create_admin_if_needed(
                db, settings, email, password, full_name, generated_password
            )


async def _create_admin_if_needed(
    db: AsyncSession,
    settings,
    email: str,
    password: str,
    full_name: str | None,
    generated_password: str | None = None,
) -> None:
    """Logique metier de creation d'admin (utilise la session passee en parametre)."""
    try:
        # Lock optimiste : check + insert atomique
        result = await db.execute(
            select(User).where(User.is_admin.is_(True)).with_for_update(nowait=True)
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
        if generated_password:
            # Spec §12 (FR-13) : SEUL le mot de passe GÉNÉRÉ est loggé, une seule
            # fois (exception documentée à la règle §6 « jamais logger password »).
            logger.warning(
                "admin_password_generated",
                email=admin.email,
                password=generated_password,
            )
            print(
                "🔑 Mot de passe admin (affiché UNE SEULE FOIS) : "
                f"{generated_password}"
            )
        print("   ATTENTION : CHANGEZ LE MOT DE PASSE A LA PREMIERE CONNEXION !")

    except Exception as e:
        logger.error("admin_bootstrap_failed", error=str(e))
        # Ne pas faire echouer le demarrage de l'API
        pass
