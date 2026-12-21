# Devoirs IA - Summary Tasks
# Génération résumés sessions pour parents

from typing import Dict, Any, List
from uuid import UUID

from celery import shared_task
import structlog

from app.config import settings
from app.services.nvidia_client import get_nvidia_client
from app.database import get_session
from app.models.session import Session
from app.models.interaction import Interaction
from sqlalchemy import select

logger = structlog.get_logger()


@shared_task(bind=True, max_retries=2)
def generate_session_summary(self, session_id: str) -> Dict[str, Any]:
    """
    Génère un résumé pédagogique de session pour le parent

    Args:
        session_id: ID de la session terminée

    Returns:
        Résumé généré + compétences/difficultés identifiées
    """
    async def _generate():
        async with get_session() as db:
            # Récupérer session + interactions
            session_result = await db.execute(
                select(Session)
                .where(Session.id == UUID(session_id))
                .options(selectinload(Session.interactions))
            )
            session = session_result.scalar_one_or_none()
            if not session:
                return {"error": "Session not found"}

            if session.status != "completed":
                return {"error": "Session not completed"}

            # Construire conversation pour LLM
            conversation = []
            for interaction in session.interactions:
                if interaction.source == "child":
                    conversation.append(f"Enfant: {interaction.input_text}")
                else:
                    conversation.append(f"IA: {interaction.output_text}")

            conversation_text = "\n".join(conversation)

            # Prompt pour résumé
            prompt = f"""Génère un résumé court pour les parents de cette session de devoirs.

Matière: {session.subject.value}
Sujet: {session.topic or "Non spécifié"}
Durée: {session.duration_seconds // 60 if session.duration_seconds else "?"} minutes
Interactions: {session.total_interactions}

Conversation:
{conversation_text}

Réponds UNIQUEMENT en JSON:
{{
  "summary": "2-3 phrases résumant ce qui a été travaillé",
  "skills_worked": ["compétence 1", "compétence 2"],
  "difficulties_noted": ["difficulté 1", "difficulté 2"],
  "next_steps": "suggestion pour la prochaine fois"
}}"""

            client = get_nvidia_client()
            result = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500,
            )

            import json
            try:
                summary_data = json.loads(result["content"])
            except json.JSONDecodeError:
                logger.warning("summary_parse_error", raw=result["content"])
                summary_data = {
                    "summary": "Résumé non généré (erreur parsing)",
                    "skills_worked": [],
                    "difficulties_noted": [],
                    "next_steps": "",
                }

            # Sauvegarder
            session.parent_summary = summary_data["summary"]
            session.skills_worked = summary_data["skills_worked"]
            session.difficulties_noted = summary_data["difficulties_noted"]
            await db.commit()

            logger.info("session_summary_generated", session_id=session_id)
            return summary_data

    import asyncio
    from sqlalchemy.orm import selectinload
    return asyncio.run(_generate())


@shared_task(bind=True)
def generate_weekly_report(self, child_id: str) -> Dict[str, Any]:
    """Génère rapport hebdomadaire pour un enfant"""
    # TODO: Implémenter
    return {"status": "not_implemented"}