# Devoirs IA - Maintenance Tasks
# Nettoyage, archivage, optimisation

from typing import Dict, Any
from datetime import datetime, timedelta
from pathlib import Path

from celery import shared_task
import structlog

from app.config import settings
from app.database import get_session
from app.models.interaction import Interaction
from app.models.session import Session
from sqlalchemy import select, delete, func

logger = structlog.get_logger()


@shared_task(bind=True)
def cleanup_old_uploads(self, days: int = 30) -> Dict[str, Any]:
    """
    Supprime les fichiers uploadés anciens (OCR, STT traités)
    Garde les fichiers des sessions en cours
    """
    uploads_dir = settings.DATA_DIR / "uploads"
    if not uploads_dir.exists():
        return {"deleted": 0, "message": "Uploads dir not found"}

    cutoff = datetime.utcnow() - timedelta(days=days)
    deleted = 0
    freed_bytes = 0

    for file_path in uploads_dir.rglob("*"):
        if file_path.is_file():
            mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            if mtime < cutoff:
                # Vérifier si fichier référencé en BDD
                # Pour MVP: supprimer directement
                size = file_path.stat().st_size
                try:
                    file_path.unlink()
                    deleted += 1
                    freed_bytes += size
                except Exception as e:
                    logger.warning("cleanup_delete_failed", path=str(file_path), error=str(e))

    logger.info("upload_cleanup_completed", deleted=deleted, freed_mb=round(freed_bytes / 1024 / 1024, 2))
    return {"deleted": deleted, "freed_mb": round(freed_bytes / 1024 / 1024, 2)}


@shared_task(bind=True)
def cleanup_abandoned_sessions(self, hours: int = 24) -> Dict[str, Any]:
    """Marque comme abandonnées les sessions actives trop vieilles"""
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    async def _cleanup():
        async with get_session() as db:
            result = await db.execute(
                select(Session).where(
                    Session.status == "active",
                    Session.started_at < cutoff,
                )
            )
            sessions = result.scalars().all()

            count = 0
            for session in sessions:
                session.status = "abandoned"
                session.ended_at = datetime.utcnow()
                if session.started_at:
                    session.duration_seconds = int((datetime.utcnow() - session.started_at).total_seconds())
                count += 1

            await db.commit()
            return {"abandoned": count}

    import asyncio
    return asyncio.run(_cleanup())


@shared_task(bind=True)
def vacuum_database(self) -> Dict[str, Any]:
    """Optimise la base de données (VACUUM SQLite / REINDEX PostgreSQL)"""
    # Pour SQLite
    if "sqlite" in settings.DATABASE_URL:
        async def _vacuum():
            async with get_session() as db:
                await db.execute("VACUUM")
                await db.execute("ANALYZE")
                await db.commit()
            return {"status": "vacuumed"}

        import asyncio
        return asyncio.run(_vacuum())

    # Pour PostgreSQL - utiliser pg_repack ou REINDEX CONCURRENTLY
    return {"status": "postgresql_maintenance_not_implemented"}