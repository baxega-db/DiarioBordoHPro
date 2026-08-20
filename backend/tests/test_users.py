from datetime import date

from app.core.security import hash_password
from app.models.identity import Permission, Role, User
from app.models.operations import Client, Diary, Project, Task


def auth_headers(client, email: str, password: str = "TestingPassword123!") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_roles(db_session):
    codes = [
        "users.read", "users.create", "users.update", "clients.read", "projects.read",
        "tasks.read", "diaries.read",
    ]
    permissions = {code: Permission(code=code, description=code) for code in codes}
    admin = Role(code="administrador", name="Administrador", permissions=list(permissions.values()))
    implementer = Role(
        code="implantador", name="Implantador",
        permissions=[permissions[code] for code in ["clients.read", "projects.read", "tasks.read", "diaries.read"]],
    )
    db_session.add_all([admin, implementer])
    db_session.flush()
    return admin, implementer


def test_admin_creates_implantador_with_assignments(client, db_session):
    admin_role, _ = create_roles(db_session)
    admin = User(
        name="Administrador", email="admin-users@example.com",
        password_hash=hash_password("TestingPassword123!"), roles=[admin_role],
    )
    assigned_client = Client(name="Cliente atribuído")
    assigned_project = Project(client=assigned_client, name="Projeto atribuído")
    db_session.add_all([admin, assigned_client, assigned_project])
    db_session.commit()

    response = client.post("/api/v1/users", headers=auth_headers(client, admin.email), json={
        "name": "Implantador Teste",
        "email": "implantador@example.com",
        "password": "InitialPassword123!",
        "role_codes": ["implantador"],
        "client_ids": [assigned_client.id],
        "project_ids": [assigned_project.id],
    })

    assert response.status_code == 201
    payload = response.json()
    assert payload["roles"][0]["code"] == "implantador"
    assert payload["assigned_clients"][0]["id"] == assigned_client.id
    assert payload["assigned_projects"][0]["id"] == assigned_project.id


def test_implantador_only_sees_assigned_scope(client, db_session):
    _, implementer_role = create_roles(db_session)
    client_linked = Client(name="Cliente vinculado")
    client_project_linked = Client(name="Cliente via projeto")
    client_hidden = Client(name="Cliente restrito")
    project_from_client = Project(client=client_linked, name="Projeto do cliente vinculado")
    project_linked = Project(client=client_project_linked, name="Projeto vinculado")
    project_hidden = Project(client=client_hidden, name="Projeto restrito")
    implementer = User(
        name="Implantador", email="scoped@example.com",
        password_hash=hash_password("TestingPassword123!"), roles=[implementer_role],
        assigned_clients=[client_linked], assigned_projects=[project_linked],
    )
    db_session.add_all([implementer, project_from_client, project_linked, project_hidden])
    db_session.flush()
    visible_task = Task(project=project_linked, created_by_id=implementer.id, title="Tarefa visível")
    hidden_task = Task(project=project_hidden, created_by_id=implementer.id, title="Tarefa restrita")
    visible_diary = Diary(
        project=project_from_client, created_by_id=implementer.id, service_date=date(2026, 8, 19), service_type="remoto",
    )
    hidden_diary = Diary(
        project=project_hidden, created_by_id=implementer.id, service_date=date(2026, 8, 19), service_type="remoto",
    )
    db_session.add_all([visible_task, hidden_task, visible_diary, hidden_diary])
    db_session.commit()
    headers = auth_headers(client, implementer.email)

    clients = client.get("/api/v1/clients", headers=headers)
    projects = client.get("/api/v1/projects", headers=headers)
    tasks = client.get("/api/v1/tasks", headers=headers)
    diaries = client.get("/api/v1/diaries", headers=headers)

    assert {item["id"] for item in clients.json()} == {client_linked.id, client_project_linked.id}
    assert {item["id"] for item in projects.json()} == {project_from_client.id, project_linked.id}
    assert {item["id"] for item in tasks.json()} == {visible_task.id}
    assert {item["id"] for item in diaries.json()} == {visible_diary.id}
    assert client.get(f"/api/v1/clients/{client_hidden.id}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/projects/{project_hidden.id}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/tasks/{hidden_task.id}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/diaries/{hidden_diary.id}", headers=headers).status_code == 404
