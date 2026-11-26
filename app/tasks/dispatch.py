import logging

from celery import Task

logger = logging.getLogger(__name__)


def enqueue(task: Task, *args) -> None:
    """Ставит задачу в очередь. Недоступность брокера не должна ронять основной запрос."""
    try:
        task.apply_async(
            args=args,
            retry=True,
            retry_policy={"max_retries": 2, "interval_start": 0, "interval_step": 0.2, "interval_max": 0.5},
        )
    except Exception:  # noqa: BLE001
        logger.exception("Не удалось поставить задачу %s в очередь", task.name)
