from app.modules.users.models import UserRole

TICKET = {"title": "Не работает принтер", "description": "Принтер на 3 этаже не печатает", "priority": "high"}


def create_ticket(client, headers):
    r = client.post("/tickets", json=TICKET, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_get_ticket(client, make_user):
    user = make_user("u@example.com")
    ticket = create_ticket(client, user)
    assert ticket["status"] == "open"
    assert ticket["priority"] == "high"

    r = client.get(f"/tickets/{ticket['id']}", headers=user)
    assert r.status_code == 200
    assert r.json()["title"] == TICKET["title"]


def test_ticket_requires_auth(client):
    assert client.post("/tickets", json=TICKET).status_code == 401


def test_user_sees_only_own_tickets(client, make_user):
    u1 = make_user("u1@example.com")
    u2 = make_user("u2@example.com")
    agent = make_user("agent@example.com", UserRole.AGENT)
    t1 = create_ticket(client, u1)
    create_ticket(client, u2)

    assert len(client.get("/tickets", headers=u1).json()) == 1
    assert client.get(f"/tickets/{t1['id']}", headers=u2).status_code == 404
    assert len(client.get("/tickets", headers=agent).json()) == 2


def test_celery_notifications_on_create(client, make_user):
    """Фоновая задача Celery (eager-режим) создаёт уведомления автору и сотруднику поддержки."""
    agent = make_user("agent@example.com", UserRole.AGENT)
    user = make_user("u@example.com")
    ticket = create_ticket(client, user)

    mine = client.get("/notifications", headers=user).json()
    assert len(mine) == 1
    assert mine[0]["ticket_id"] == ticket["id"]
    assert "принята" in mine[0]["message"]

    staff = client.get("/notifications", headers=agent).json()
    assert len(staff) == 1
    assert "Новая заявка" in staff[0]["message"]


def test_change_status_rbac_and_notification(client, make_user):
    user = make_user("u@example.com")
    agent = make_user("agent@example.com", UserRole.AGENT)
    ticket = create_ticket(client, user)
    url = f"/tickets/{ticket['id']}/status"

    assert client.patch(url, json={"status": "resolved"}, headers=user).status_code == 403

    r = client.patch(url, json={"status": "in_progress"}, headers=agent)
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"

    messages = [n["message"] for n in client.get("/notifications", headers=user).json()]
    assert any("in_progress" in m for m in messages)


def test_filter_by_status(client, make_user):
    user = make_user("u@example.com")
    agent = make_user("agent@example.com", UserRole.AGENT)
    t = create_ticket(client, user)
    create_ticket(client, user)
    client.patch(f"/tickets/{t['id']}/status", json={"status": "closed"}, headers=agent)

    closed = client.get("/tickets", params={"status": "closed"}, headers=user).json()
    assert [x["id"] for x in closed] == [t["id"]]


def test_only_admin_deletes_ticket(client, make_user):
    user = make_user("u@example.com")
    agent = make_user("agent@example.com", UserRole.AGENT)
    admin = make_user("admin@example.com", UserRole.ADMIN)
    ticket = create_ticket(client, user)
    url = f"/tickets/{ticket['id']}"

    assert client.delete(url, headers=user).status_code == 403
    assert client.delete(url, headers=agent).status_code == 403
    assert client.delete(url, headers=admin).status_code == 204
    assert client.get(url, headers=admin).status_code == 404


def test_comments_flow(client, make_user):
    user = make_user("u@example.com")
    agent = make_user("agent@example.com", UserRole.AGENT)
    other = make_user("other@example.com")
    ticket = create_ticket(client, user)
    url = f"/tickets/{ticket['id']}/comments"

    assert client.post(url, json={"text": "Помогите"}, headers=user).status_code == 201
    assert client.post(url, json={"text": "Уже разбираемся"}, headers=agent).status_code == 201

    comments = client.get(url, headers=user).json()
    assert [c["text"] for c in comments] == ["Помогите", "Уже разбираемся"]

    # чужой пользователь не видит заявку и не может комментировать
    assert client.get(url, headers=other).status_code == 404
    assert client.post(url, json={"text": "hi"}, headers=other).status_code == 404


def test_mark_notification_read(client, make_user):
    user = make_user("u@example.com")
    create_ticket(client, user)
    n = client.get("/notifications", headers=user).json()[0]
    assert n["is_read"] is False
    r = client.post(f"/notifications/{n['id']}/read", headers=user)
    assert r.json()["is_read"] is True
