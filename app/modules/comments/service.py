from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.comments.models import Comment
from app.modules.comments.schemas import CommentCreate
from app.modules.tickets import service as tickets_service
from app.modules.users.models import User


def add_comment(db: Session, ticket_id: int, data: CommentCreate, user: User) -> Comment:
    ticket = tickets_service.get_ticket_for_user(db, ticket_id, user)  # проверка доступа
    comment = Comment(ticket_id=ticket.id, author_id=user.id, text=data.text)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def list_comments(db: Session, ticket_id: int, user: User) -> list[Comment]:
    ticket = tickets_service.get_ticket_for_user(db, ticket_id, user)
    return list(db.scalars(select(Comment).where(Comment.ticket_id == ticket.id).order_by(Comment.id)))
