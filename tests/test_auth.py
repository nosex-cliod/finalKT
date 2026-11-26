from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.modules.users.models import User


def test_register_hashes_password(client):
    r = client.post(
        "/auth/register", json={"email": "Alice@Example.com", "full_name": "Alice", "password": "secret123"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"
    assert "password" not in body and "hashed_password" not in body

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.com"))
        assert user.hashed_password != "secret123"
        assert user.hashed_password.startswith("$2")  # bcrypt


def test_register_duplicate_email(client):
    payload = {"email": "a@example.com", "full_name": "A", "password": "secret123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409


def test_register_validation(client):
    r = client.post("/auth/register", json={"email": "bad", "full_name": "A", "password": "short"})
    assert r.status_code == 422


def test_login_and_me(client, make_user):
    headers = make_user("bob@example.com")
    r = client.get("/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "bob@example.com"


def test_login_wrong_password(client, make_user):
    make_user("bob@example.com")
    r = client.post("/auth/login", data={"username": "bob@example.com", "password": "wrong-password"})
    assert r.status_code == 401


def test_protected_endpoint_requires_token(client):
    assert client.get("/users/me").status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_login_rate_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_login", "3/minute")
    data = {"username": "nobody@example.com", "password": "whatever123"}
    codes = [client.post("/auth/login", data=data).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 429, 429]


def test_cors_explicit_origin(client):
    headers = {"Origin": "http://localhost:8081", "Access-Control-Request-Method": "GET"}
    ok = client.options("/health", headers=headers)
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:8081"

    headers["Origin"] = "http://evil.example.org"
    bad = client.options("/health", headers=headers)
    assert "access-control-allow-origin" not in bad.headers
