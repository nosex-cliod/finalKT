from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification


def add_notification(db: Session, user_id: int, message: str, ticket_id: int | None = None) -> Notification:
    """Добавляет уведомление в сессию (commit делает вызывающий код)."""
    notification = Notification(user_id=user_id, ticket_id=ticket_id, message=message[:500])
    db.add(notification)
    return notification


def list_for_user(db: Session, user_id: int, skip: int, limit: int) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt))


def mark_read(db: Session, user_id: int, notification_id: int) -> Notification:
    notification = db.get(Notification, notification_id)
    if notification is None or notification.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Уведомление не найдено")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification
