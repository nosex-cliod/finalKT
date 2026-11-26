from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "helpdesk",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.notifications"],
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    broker_connection_retry_on_startup=True,
    task_always_eager=settings.celery_task_always_eager,  # True только в тестах
    task_eager_propagates=True,
)
