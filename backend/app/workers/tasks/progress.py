# Devoirs IA - Progress Tasks
# Mise à jour scores de maîtrise / progression

from typing import Dict, Any
from uuid import UUID

from celery import shared_task
import structlog

from app.database import get_session
from app.models.progression import Progression, MasteryLevel
from app.models.session import Session
from app.models.interaction import Interaction
from sqlalchemy import select, func

logger = structlog.get_logger()


@shared_task(bind=True)
def update_mastery_scores(self) -> Dict[str, Any]:
    """
    Met à jour les niveaux de maîtrise basés sur les interactions récentes
    Exécuté périodiquement (toutes les 30 min)
    """
    async def _update():
        async with get_session() as db:
            # Récupérer toutes les progressions à mettre à jour
            # (celles avec activité récente)
            result = await db.execute(
                select(Progression).where(Progression.last_activity_at.is_not(None))
            )
            progressions = result.scalars().all()

            updated = 0
            for prog in progressions:
                old_level = prog.mastery_level
                new_level = _calculate_mastery_level(prog)

                if new_level != old_level:
                    prog.mastery_level = new_level
                    updated += 1

            await db.commit()

            logger.info("mastery_scores_updated", count=updated)
            return {"updated": updated}

    import asyncio
    return asyncio.run(_update())


def _calculate_mastery_level(prog: Progression) -> MasteryLevel:
    """Calcule le niveau de maîtrise basé sur stats"""
    if prog.total_attempts == 0:
        return MasteryLevel.NOT_STARTED

    success_rate = prog.success_rate
    confidence = prog.confidence_score

    # Logique de seuils
    if success_rate >= 0.9 and confidence >= 0.8 and prog.total_attempts >= 5:
        return MasteryLevel.MASTERED
    elif success_rate >= 0.75 and confidence >= 0.6 and prog.total_attempts >= 3:
        return MasteryLevel.ACQUIRED
    elif success_rate >= 0.5 or prog.total_attempts >= 2:
        return MasteryLevel.IN_PROGRESS
    elif prog.total_attempts > 0 and success_rate < 0.4:
        return MasteryLevel.DIFFICULT
    else:
        return MasteryLevel.NOT_STARTED


@shared_task(bind=True)
def update_progression_from_interaction(self, interaction_id: str) -> Dict[str, Any]:
    """Met à jour la progression suite à une interaction validée"""
    # TODO: Implémenter logique incrémentale
    return {"status": "not_implemented"}