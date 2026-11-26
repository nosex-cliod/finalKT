from fastapi import APIRouter, Query

from app.core.database import DbSession
from app.core.deps import CurrentUser
from app.modules.notifications import service
from app.modules.notifications.schemas import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
def my_notifications(
    db: DbSession,
    user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """Уведомления текущего пользователя (создаются фоновыми задачами Celery)."""
    return service.list_for_user(db, user.id, skip, limit)


@router.post("/{notification_id}/read", response_model=NotificationRead)
def read_notification(notification_id: int, db: DbSession, user: CurrentUser):
    return service.mark_read(db, user.id, notification_id)
