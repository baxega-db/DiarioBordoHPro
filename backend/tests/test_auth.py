from app.core.security import hash_password
from app.models.identity import Permission, Role, User


def create_admin(db_session):
    permission = Permission(code="users.read", description="Consultar usuários")
    role = Role(code="administrador", name="Administrador", permissions=[permission])
    user = User(
        name="Administrador",
        email="admin@example.com",
        password_hash=hash_password("TestingPassword123!"),
        roles=[role],
    )
    db_session.add(user)
    db_session.commit()
    return user


def test_login_and_me(client, db_session):
    create_admin(db_session)
    login = client.post("/api/v1/auth/login", json={
        "email": "admin@example.com",
        "password": "TestingPassword123!",
    })
    assert login.status_code == 200
    tokens = login.json()
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "admin@example.com"


def test_invalid_login(client):
    response = client.post("/api/v1/auth/login", json={
        "email": "inexistente@example.com",
        "password": "TestingPassword123!",
    })
    assert response.status_code == 401


def test_password_reset(client, db_session):
    create_admin(db_session)
    requested = client.post("/api/v1/auth/password-reset/request", json={"email": "admin@example.com"})
    assert requested.status_code == 202
    token = requested.json()["development_token"]
    assert token

    confirmed = client.post("/api/v1/auth/password-reset/confirm", json={
        "token": token,
        "new_password": "NewTestingPassword456!",
    })
    assert confirmed.status_code == 204
    login = client.post("/api/v1/auth/login", json={
        "email": "admin@example.com",
        "password": "NewTestingPassword456!",
    })
    assert login.status_code == 200
