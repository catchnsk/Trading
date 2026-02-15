from celery import Celery
from celery.schedules import crontab
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "trading",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_max_tasks_per_child=100,
)

celery_app.conf.beat_schedule = {
    "run-strategies-every-minute": {
        "task": "app.tasks.strategy_task.run_enabled_strategies",
        "schedule": 60.0,
    },
}

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])
