# Devoirs IA - Moderation Tasks
# Tâches asynchrones pour modération contenu + alertes parents

from typing import Any, Dict
from uuid import UUID

import structlog
from celery import shared_task
from sqlalchemy import select

from app.database import get_session
from app.models.alert import Alert, AlertCategory, AlertLevel, AlertStatus
from app.models.child import Child
from app.models.user import User
from app.services.llm_client import get_llm_client

logger = structlog.get_logger()


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
async def moderate_content(self, text: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Modère un contenu (entrée enfant ou sortie IA)

    Args:
        text: Texte à modérer
        context: {session_id, child_id, interaction_id, source: "child|ai"}

    Returns:
        Résultat modération + alerte créée si flagged
    """
    try:
        client = get_llm_client()

        # Appel modération LLM
        mod_result = await client.moderate_content(
            text=text,
            context=context.get("source", "child"),
        )

        # Si flagged, créer alerte
        if mod_result.get("flagged"):
            alert_result = await _create_alert(
                child_id=UUID(context["child_id"]),
                session_id=(
                    UUID(context["session_id"]) if context.get("session_id") else None
                ),
                interaction_id=(
                    UUID(context["interaction_id"])
                    if context.get("interaction_id")
                    else None
                ),
                category=mod_result["categories"],
                level=mod_result["level"],
                confidence=mod_result["confidence"],
                excerpt=text[:500],
                detection_method="llm_judge",
            )
            mod_result["alert_id"] = alert_result.get("alert_id")

        return mod_result

    except Exception as e:
        logger.exception("moderation_failed", error=str(e))
        raise self.retry(exc=e)


async def _create_alert(
    child_id: UUID,
    category: Dict[str, bool],
    level: str,
    confidence: float,
    excerpt: str,
    detection_method: str,
    session_id: UUID | None = None,
    interaction_id: UUID | None = None,
) -> Dict[str, Any]:
    """Crée une alerte en base et envoie notification"""

    # Déterminer catégorie principale (priorité)
    category_priority = [
        "self_harm",
        "radicalization",
        "sexual",
        "violence",
        "harassment",
        "drugs",
        "alcohol",
        "other",
    ]
    main_category = "other"
    for cat in category_priority:
        if category.get(cat):
            main_category = cat
            break

    async with get_session() as db:
        # Récupérer enfant + parent pour email
        child_result = await db.execute(select(Child).where(Child.id == child_id))
        child = child_result.scalar_one_or_none()
        if not child:
            return {"error": "Child not found"}

        parent_result = await db.execute(select(User).where(User.id == child.parent_id))
        parent = parent_result.scalar_one_or_none()

        # Créer alerte
        alert = Alert(
            child_id=child_id,
            session_id=session_id,
            interaction_id=interaction_id,
            category=AlertCategory(main_category),
            level=AlertLevel(level),
            status=AlertStatus.NEW,
            excerpt=excerpt,
            detection_method=detection_method,
            confidence_score=confidence,
        )
        db.add(alert)
        await db.commit()
        await db.refresh(alert)

        # Envoyer email si parent configuré
        if parent and parent.notification_email:
            from app.workers.tasks.email import send_alert_email

            send_alert_email.delay(str(alert.id), str(parent.id))

        logger.warning(
            "alert_created",
            alert_id=str(alert.id),
            child_id=str(child_id),
            category=main_category,
            level=level,
        )

        return {"alert_id": str(alert.id)}


@shared_task(bind=True)
def batch_moderate_history(self, child_id: str, days: int = 7) -> Dict[str, Any]:
    """Modération en lot de l'historique (pour rétroactivité)"""
    # TODO: Implémenter
    logger.info("batch_moderate_not_implemented")
    return {"status": "not_implemented"}
