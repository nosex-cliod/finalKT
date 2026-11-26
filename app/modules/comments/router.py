from fastapi import APIRouter, status

from app.core.database import DbSession
from app.core.deps import CurrentUser
from app.modules.comments import service
from app.modules.comments.schemas import CommentCreate, CommentRead

router = APIRouter(prefix="/tickets/{ticket_id}/comments", tags=["comments"])


@router.post("", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
def add_comment(ticket_id: int, data: CommentCreate, db: DbSession, user: CurrentUser):
    return service.add_comment(db, ticket_id, data, user)


@router.get("", response_model=list[CommentRead])
def list_comments(ticket_id: int, db: DbSession, user: CurrentUser):
    return service.list_comments(db, ticket_id, user)
