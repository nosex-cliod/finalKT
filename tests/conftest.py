import os

# Настройки тестов задаются ДО импорта приложения
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["RATE_LIMIT_STORAGE_URI"] = "memory://"
os.environ["RATE_LIMIT_LOGIN"] = "1000/minute"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"  # задачи Celery выполняются синхронно, без Redis
os.environ["CORS_ORIGINS"] = "http://localhost:8081"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import models  # noqa: E402,F401
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.limiter import limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.users.models import User, UserRole  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    Base.metadata.create_all(engine)
    limiter.reset()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_user(client):
    """Регистрирует пользователя, при необходимости меняет роль и возвращает заголовок Authorization."""

    def _make(email: str, role: UserRole = UserRole.USER, password: str = "password123") -> dict:
        r = client.post("/auth/register", json={"email": email, "full_name": "Test User", "password": password})
        assert r.status_code == 201, r.text
        if role != UserRole.USER:
            with SessionLocal() as db:
                user = db.scalar(select(User).where(User.email == email))
                user.role = role
                db.commit()
        r = client.post("/auth/login", data={"username": email, "password": password})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _make
