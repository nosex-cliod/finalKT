from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.database import DbSession
from app.core.deps import CurrentUser, require_roles
from app.modules.users import service
from app.modules.users.models import User, UserRole
from app.modules.users.schemas import UserRead, UserRoleUpdate

router = APIRouter(prefix="/users", tags=["users"])

AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]


@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser):
    return user


@router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    _: AdminUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    return service.list_users(db, skip, limit)


@router.patch("/{user_id}/role", response_model=UserRead)
def change_role(user_id: int, data: UserRoleUpdate, db: DbSession, _: AdminUser):
    return service.set_role(db, user_id, data.role)
