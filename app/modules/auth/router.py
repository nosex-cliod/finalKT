from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.database import DbSession
from app.core.limiter import limiter
from app.modules.auth import service
from app.modules.auth.schemas import Token
from app.modules.users import service as users_service
from app.modules.users.schemas import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession):
    """Регистрация. Новый пользователь всегда получает роль `user`."""
    return users_service.create_user(db, data)


@router.post("/login", response_model=Token)
@limiter.limit(lambda: settings.rate_limit_login)
def login(request: Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """OAuth2 Password Flow: поле `username` содержит email. Ограничение — rate limit по IP."""
    user = service.authenticate(db, form.username, form.password)
    return service.issue_token(user)
