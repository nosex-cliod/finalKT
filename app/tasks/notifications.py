import logging

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app import models  # noqa: F401  (регистрирует все модели для мапперов SQLAlchemy)
from app.core.database import SessionLocal
from app.modules.notifications.service import add_notification
from app.modules.tickets.models import Ticket
from app.modules.users.models import User, UserRole
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

_RETRY = {"autoretry_for": (SQLAlchemyError,), "retry_backoff": True, "retry_kwargs": {"max_retries": 3}}


def _send_email_stub(user: User, message: str) -> None:
    """Имитация отправки письма (в реальном проекте здесь SMTP / почтовый сервис)."""
    logger.info("EMAIL to=%s: %s", user.email, message)


@celery_app.task(name="notifications.ticket_created", **_RETRY)
def notify_ticket_created(ticket_id: int) -> int:
    """Уведомляет автора и всех сотрудников поддержки о новой заявке. Возвращает число уведомлений."""
    with SessionLocal() as db:
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            return 0

        author = db.get(User, ticket.author_id)
        staff = db.scalars(
            select(User).where(User.role.in_([UserRole.AGENT, UserRole.ADMIN]), User.is_active.is_(True))
        ).all()

        count = 0
        author_msg = f"Ваша заявка #{ticket.id} «{ticket.title}» принята"
        add_notification(db, author.id, author_msg, ticket.id)
        _send_email_stub(author, author_msg)
        count += 1

        staff_msg = f"Новая заявка #{ticket.id} «{ticket.title}» (приоритет: {ticket.priority.value})"
        for member in staff:
            if member.id == author.id:
                continue
            add_notification(db, member.id, staff_msg, ticket.id)
            _send_email_stub(member, staff_msg)
            count += 1

        db.commit()
        return count


@celery_app.task(name="notifications.status_changed", **_RETRY)
def notify_status_changed(ticket_id: int, old_status: str, new_status: str) -> int:
    """Уведомляет автора заявки о смене статуса."""
    with SessionLocal() as db:
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            return 0
        author = db.get(User, ticket.author_id)
        message = f"Статус заявки #{ticket.id} изменён: {old_status} → {new_status}"
        add_notification(db, author.id, message, ticket.id)
        _send_email_stub(author, message)
        db.commit()
        return 1
