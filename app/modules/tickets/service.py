from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.tickets.models import Ticket, TicketStatus
from app.modules.tickets.schemas import TicketCreate
from app.modules.users.models import User, UserRole


def create_ticket(db: Session, data: TicketCreate, author: User) -> Ticket:
    ticket = Ticket(title=data.title, description=data.description, priority=data.priority, author_id=author.id)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_tickets(db: Session, user: User, status_filter: TicketStatus | None, skip: int, limit: int) -> list[Ticket]:
    stmt = select(Ticket).order_by(Ticket.id.desc())
    if user.role == UserRole.USER:  # обычный пользователь видит только свои заявки
        stmt = stmt.where(Ticket.author_id == user.id)
    if status_filter is not None:
        stmt = stmt.where(Ticket.status == status_filter)
    return list(db.scalars(stmt.offset(skip).limit(limit)))


def get_ticket_for_user(db: Session, ticket_id: int, user: User) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None or (user.role == UserRole.USER and ticket.author_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Заявка не найдена")
    return ticket


def change_status(db: Session, ticket: Ticket, new_status: TicketStatus) -> tuple[Ticket, TicketStatus]:
    old_status = ticket.status
    ticket.status = new_status
    db.commit()
    db.refresh(ticket)
    return ticket, old_status


def delete_ticket(db: Session, ticket: Ticket) -> None:
    db.delete(ticket)
    db.commit()
