from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import DbSession
from app.core.deps import CurrentUser, require_roles
from app.modules.tickets import service
from app.modules.tickets.models import TicketStatus
from app.modules.tickets.schemas import TicketCreate, TicketRead, TicketStatusUpdate
from app.modules.users.models import User, UserRole
from app.tasks.dispatch import enqueue
from app.tasks.notifications import notify_status_changed, notify_ticket_created

router = APIRouter(prefix="/tickets", tags=["tickets"])

StaffUser = Annotated[User, Depends(require_roles(UserRole.AGENT, UserRole.ADMIN))]
AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(data: TicketCreate, db: DbSession, user: CurrentUser):
    ticket = service.create_ticket(db, data, user)
    # Фоновая задача Celery: уведомления автору и сотрудникам поддержки
    enqueue(notify_ticket_created, ticket.id)
    return ticket


@router.get("", response_model=list[TicketRead])
def list_tickets(
    db: DbSession,
    user: CurrentUser,
    status_filter: TicketStatus | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return service.list_tickets(db, user, status_filter, skip, limit)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: int, db: DbSession, user: CurrentUser):
    return service.get_ticket_for_user(db, ticket_id, user)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
def update_status(ticket_id: int, data: TicketStatusUpdate, db: DbSession, staff: StaffUser):
    """RBAC: менять статус могут только роли `agent` и `admin`."""
    ticket = service.get_ticket_for_user(db, ticket_id, staff)
    ticket, old_status = service.change_status(db, ticket, data.status)
    if old_status != ticket.status:
        enqueue(notify_status_changed, ticket.id, old_status.value, ticket.status.value)
    return ticket


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: int, db: DbSession, admin: AdminUser):
    """RBAC: удалять заявки может только `admin`."""
    ticket = service.get_ticket_for_user(db, ticket_id, admin)
    service.delete_ticket(db, ticket)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
