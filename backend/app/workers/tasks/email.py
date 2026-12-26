# Devoirs IA - Email Tasks
# Envoi emails alertes, digests, notifications

import asyncio
import html
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any, Dict
from uuid import UUID

import structlog
from aiosmtplib import send
from celery import shared_task
from sqlalchemy import select

from app.config import settings
from app.database import get_session
from app.models.alert import Alert
from app.models.user import User

logger = structlog.get_logger()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_alert_email(self, alert_id: str, parent_id: str) -> Dict[str, Any]:
    """
    Envoie email d'alerte au parent

    Args:
        alert_id: ID de l'alerte
        parent_id: ID du parent destinataire
    """

    async def _send():
        async with get_session() as db:
            # Récupérer alerte + parent
            alert_result = await db.execute(
                select(Alert).where(Alert.id == UUID(alert_id))
            )
            alert = alert_result.scalar_one_or_none()

            parent_result = await db.execute(
                select(User).where(User.id == UUID(parent_id))
            )
            parent = parent_result.scalar_one_or_none()

            if not alert or not parent:
                return {"error": "Alert or parent not found"}

            if alert.email_sent:
                return {"status": "already_sent"}

            # Échapper l'extrait pour éviter XSS dans l'email HTML
            safe_excerpt = html.escape(alert.excerpt)
            safe_child_name = html.escape(str(alert.child_id))
            safe_parent_name = html.escape(parent.full_name or "Parent")
            safe_category = html.escape(alert.category.value)
            safe_level = html.escape(alert.level.value)
            safe_method = html.escape(alert.detection_method)

            # Construire email
            subject = f"🚨 Alerte Devoirs IA - {alert.category.value.upper()} ({alert.level.value})"

            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background: #fee2e2; border: 1px solid #ef4444; border-radius: 8px; padding: 20px; margin-bottom: 20px;">
                    <h2 style="color: #991b1b; margin: 0;">⚠️ Alerte de sécurité détectée</h2>
                </div>

                <p>Bonjour <strong>{safe_parent_name}</strong>,</p>

                <p>Notre système de modération a détecté un contenu potentiellement sensible dans l'activité de <strong>{safe_child_name}</strong>.</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 10px; border: 1px solid #e5e7eb; background: #f9fafb;"><strong>Catégorie</strong></td><td style="padding: 10px; border: 1px solid #e5e7eb;">{safe_category}</td></tr>
                    <tr><td style="padding: 10px; border: 1px solid #e5e7eb; background: #f9fafb;"><strong>Niveau</strong></td><td style="padding: 10px; border: 1px solid #e5e7eb;">{safe_level.upper()}</td></tr>
                    <tr><td style="padding: 10px; border: 1px solid #e5e7eb; background: #f9fafb;"><strong>Confiance</strong></td><td style="padding: 10px; border: 1px solid #e5e7eb;">{alert.confidence_score:.0%}</td></tr>
                    <tr><td style="padding: 10px; border: 1px solid #e5e7eb; background: #f9fafb;"><strong>Heure</strong></td><td style="padding: 10px; border: 1px solid #e5e7eb;">{alert.created_at.strftime('%d/%m/%Y %H:%M')}</td></tr>
                    <tr><td style="padding: 10px; border: 1px solid #e5e7eb; background: #f9fafb;"><strong>Méthode</strong></td><td style="padding: 10px; border: 1px solid #e5e7eb;">{safe_method}</td></tr>
                </table>

                <div style="background: #f3f4f6; border-radius: 8px; padding: 15px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Extrait détecté :</strong></p>
                    <p style="font-family: monospace; white-space: pre-wrap; margin: 10px 0 0 0;">{safe_excerpt}</p>
                </div>

                <p>
                    <a href="{settings.FRONTEND_URL}/alerts/{alert.id}" style="background: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Voir l'alerte sur le dashboard
                    </a>
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e5e7eb;">
                <p style="color: #6b7280; font-size: 14px;">
                    Cette alerte a été générée automatiquement. Elle peut être un faux positif.
                    Connectez-vous au dashboard pour la marquer comme résolue ou faux positif.
                </p>
            </body>
            </html>
            """

            text_content = f"""
Alerte Devoirs IA - {alert.category.value.upper()} ({alert.level.value})

Bonjour {safe_parent_name},

Notre système a détecté un contenu sensible pour {safe_child_name} :

Catégorie: {safe_category}
Niveau: {safe_level}
Confiance: {alert.confidence_score:.0%}
Heure: {alert.created_at.strftime('%d/%m/%Y %H:%M')}

Extrait: {alert.excerpt}

Voir sur le dashboard: {settings.FRONTEND_URL}/alerts/{alert.id}

Cette alerte peut être un faux positif. Connectez-vous pour la gérer.
            """

            # Envoyer
            message = EmailMessage()
            message["From"] = settings.ALERT_FROM_EMAIL
            message["To"] = parent.email
            message["Subject"] = subject
            message.set_content(text_content)
            message.add_alternative(html_content, subtype="html")

            await send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=settings.SMTP_USE_TLS,
            )

            # Marquer comme envoyé
            alert.email_sent = True
            alert.email_sent_at = datetime.now(timezone.utc)
            await db.commit()

            logger.info("alert_email_sent", alert_id=alert_id, parent_id=parent_id)
            return {"status": "sent"}

    return asyncio.run(_send())


@shared_task(bind=True)
def send_daily_digests(self) -> Dict[str, Any]:
    """Envoie digest quotidien aux parents qui l'ont activé"""
    # TODO: Implémenter
    logger.info("daily_digest_not_implemented")
    return {"status": "not_implemented"}


@shared_task(bind=True, max_retries=3)
def send_welcome_email(self, user_id: str) -> Dict[str, Any]:
    """Email de bienvenue à l'inscription"""
    # TODO: Implémenter
    return {"status": "not_implemented"}


@shared_task(bind=True, max_retries=3)
def send_password_reset_email(self, user_id: str, reset_token: str) -> Dict[str, Any]:
    """Email de réinitialisation mot de passe"""
    # TODO: Implémenter
    return {"status": "not_implemented"}
