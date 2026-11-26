from app.modules.users.models import UserRole


def test_admin_lists_users(client, make_user):
    admin = make_user("admin@example.com", UserRole.ADMIN)
    r = client.get("/users", headers=admin)
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_regular_user_cannot_list_users(client, make_user):
    user = make_user("u@example.com")
    assert client.get("/users", headers=user).status_code == 403


def test_admin_changes_role(client, make_user):
    admin = make_user("admin@example.com", UserRole.ADMIN)
    make_user("u@example.com")
    users = client.get("/users", headers=admin).json()
    target = next(u for u in users if u["email"] == "u@example.com")
    r = client.patch(f"/users/{target['id']}/role", json={"role": "agent"}, headers=admin)
    assert r.status_code == 200
    assert r.json()["role"] == "agent"


def test_agent_cannot_change_role(client, make_user):
    agent = make_user("agent@example.com", UserRole.AGENT)
    assert client.patch("/users/1/role", json={"role": "admin"}, headers=agent).status_code == 403
