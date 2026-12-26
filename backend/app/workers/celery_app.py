# Devoirs IA - Celery App
# Configuration file d'attente pour tâches asynchrones (OCR, STT, emails, modération)

from celery import Celery
from celery.schedules import crontab

from app.config import settings

# Création app Celery
celery_app = Celery(
    "devoirs_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.tasks.ocr",
        "app.workers.tasks.stt",
        "app.workers.tasks.moderation",
        "app.workers.tasks.email",
        "app.workers.tasks.summary",
    ],
)

# Configuration
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Timezone
    timezone="Europe/Paris",
    enable_utc=True,
    # Task routing
    task_routes={
        "app.workers.tasks.ocr.*": {"queue": "heavy"},
        "app.workers.tasks.stt.*": {"queue": "heavy"},
        "app.workers.tasks.moderation.*": {"queue": "moderation"},
        "app.workers.tasks.email.*": {"queue": "email"},
        "app.workers.tasks.summary.*": {"queue": "default"},
    },
    # Worker settings
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Result backend
    result_expires=3600,
    result_compression="gzip",
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
    # Beat schedule (tâches périodiques)
    beat_schedule={
        "cleanup-old-uploads": {
            "task": "app.workers.tasks.maintenance.cleanup_old_uploads",
            "schedule": crontab(hour=3, minute=0),  # Tous les jours à 3h
        },
        "generate-daily-digests": {
            "task": "app.workers.tasks.email.send_daily_digests",
            "schedule": crontab(hour=8, minute=0),  # Tous les jours à 8h
        },
        "update-progress-scores": {
            "task": "app.workers.tasks.progress.update_mastery_scores",
            "schedule": crontab(minute="*/30"),  # Toutes les 30 min
        },
    },
)

# Auto-discovery des tâches
celery_app.autodiscover_tasks(["app.workers"])


@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Tâche de test"""
    print(f"Request: {self.request!r}")


if __name__ == "__main__":
    celery_app.start()
