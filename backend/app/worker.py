from celery import Celery

from app.core.config import settings

celery_app = Celery("diario_bordo", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="America/Sao_Paulo",
    enable_utc=True,
)


@celery_app.task(name="system.ping")
def ping() -> str:
    return "pong"

