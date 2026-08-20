from app.core.security import hash_password
from app.models.identity import Permission, Role, User


def authenticated_headers(client, db_session):
    codes = [
        "clients.read", "clients.manage", "projects.read", "projects.manage", "tasks.read", "tasks.create", "tasks.update",
        "diaries.read", "diaries.create", "diaries.update", "diaries.finalize", "diaries.reopen",
    ]
    permissions = [Permission(code=code, description=code) for code in codes]
    role = Role(code="coordenador", name="Coordenador", permissions=permissions)
    user = User(name="Coordenador", email="coordenador@example.com", password_hash=hash_password("TestingPassword123!"), roles=[role])
    db_session.add(user)
    db_session.commit()
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": "TestingPassword123!"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_task_lifecycle(client, db_session):
    headers = authenticated_headers(client, db_session)
    created_client = client.post("/api/v1/clients", headers=headers, json={"name": "Cliente Teste"})
    assert created_client.status_code == 201
    created_project = client.post("/api/v1/projects", headers=headers, json={
        "client_id": created_client.json()["id"], "name": "Implantação ERP",
    })
    assert created_project.status_code == 201
    created_task = client.post("/api/v1/tasks", headers=headers, json={
        "project_id": created_project.json()["id"],
        "title": "Configurar plano de contas",
        "description": "Validar estrutura com o financeiro",
        "responsible_id": None,
        "priority": "alta",
        "due_date": "2026-08-30",
        "steps": [{"title": "Receber plano atual"}, {"title": "Importar estrutura"}],
    })
    assert created_task.status_code == 201
    task = created_task.json()
    assert task["responsible"] is None
    assert task["completion_percentage"] == 0
    assert len(task["steps"]) == 2

    step = task["steps"][0]
    updated_step = client.patch(
        f"/api/v1/tasks/{task['id']}/steps/{step['id']}", headers=headers, json={"is_completed": True},
    )
    assert updated_step.status_code == 200
    detail = client.get(f"/api/v1/tasks/{task['id']}", headers=headers)
    assert detail.json()["completion_percentage"] == 50

    comment = client.post(f"/api/v1/tasks/{task['id']}/comments", headers=headers, json={"content": "Etapa validada."})
    assert comment.status_code == 201
    assert client.get("/api/v1/tasks", headers=headers).json()[0]["comments"][0]["content"] == "Etapa validada."


def test_client_contact_and_project_management(client, db_session):
    headers = authenticated_headers(client, db_session)
    created = client.post("/api/v1/clients", headers=headers, json={
        "name": "Empresa Exemplo Ltda", "trade_name": "Empresa Exemplo", "document": "12.345.678/0001-90",
        "email": "contato@example.com", "phone": "(19) 3333-4444", "city": "Piracicaba", "state": "sp",
    })
    assert created.status_code == 201
    assert created.json()["document"] == "12345678000190"
    assert created.json()["state"] == "SP"
    client_id = created.json()["id"]
    contact = client.post(f"/api/v1/clients/{client_id}/contacts", headers=headers, json={
        "name": "Maria Silva", "position": "Gerente de projeto", "email": "maria@example.com", "is_primary": True,
    })
    assert contact.status_code == 201
    updated = client.patch(f"/api/v1/clients/{client_id}", headers=headers, json={"phone": "(19) 99999-0000"})
    assert updated.status_code == 200
    assert updated.json()["contacts"][0]["is_primary"] is True

    project = client.post("/api/v1/projects", headers=headers, json={
        "client_id": client_id, "name": "Implantação Comercial", "internal_code": "IMP-001",
        "status": "em_andamento", "start_date": "2026-08-19",
    })
    assert project.status_code == 201
    project_id = project.json()["id"]
    concluded = client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"status": "concluido"})
    assert concluded.status_code == 200
    assert concluded.json()["actual_end_date"] is not None
    detail = client.get(f"/api/v1/clients/{client_id}", headers=headers)
    assert detail.json()["project_count"] == 1


def test_cnpj_and_state_validation(client, db_session):
    headers = authenticated_headers(client, db_session)
    invalid_cnpj = client.post("/api/v1/clients", headers=headers, json={"name": "Cliente inválido", "document": "123"})
    assert invalid_cnpj.status_code == 422
    invalid_state = client.post("/api/v1/clients", headers=headers, json={"name": "Cliente inválido", "state": "XX"})
    assert invalid_state.status_code == 422


def test_user_options_accepts_legacy_internal_email(client, db_session):
    headers = authenticated_headers(client, db_session)
    legacy = User(name="Administrador legado", email="admin@empresa.local", password_hash=hash_password("TestingPassword123!"))
    db_session.add(legacy)
    db_session.commit()
    response = client.get("/api/v1/users/options", headers=headers)
    assert response.status_code == 200
    assert any(item["email"] == "admin@empresa.local" for item in response.json())


def test_diary_lifecycle_and_finalized_lock(client, db_session):
    headers = authenticated_headers(client, db_session)
    created_client = client.post("/api/v1/clients", headers=headers, json={"name": "Cliente Diário"})
    project = client.post("/api/v1/projects", headers=headers, json={
        "client_id": created_client.json()["id"], "name": "Implantação Financeira",
    })
    task = client.post("/api/v1/tasks", headers=headers, json={
        "project_id": project.json()["id"], "title": "Validar regras fiscais", "responsible_id": None,
    })
    created = client.post("/api/v1/diaries", headers=headers, json={
        "project_id": project.json()["id"], "service_date": "2026-08-19", "service_type": "presencial",
        "start_time": "09:00", "end_time": "12:00", "location": "Sede do cliente",
        "summary": "Cadastros e regras fiscais revisados com a equipe.", "next_steps": "Executar testes de emissão.",
        "task_ids": [task.json()["id"]], "activities": [
            {"title": "Revisão dos cadastros"}, {"title": "Validação das regras fiscais"},
        ],
    })
    assert created.status_code == 201
    diary = created.json()
    assert diary["status"] == "rascunho"
    assert diary["code"].startswith("DB-2026-")
    assert diary["related_tasks"][0]["title"] == "Validar regras fiscais"
    assert len(diary["activities"]) == 2

    finalized = client.post(f"/api/v1/diaries/{diary['id']}/finalize", headers=headers)
    assert finalized.status_code == 200
    assert finalized.json()["status"] == "finalizado"
    blocked = client.patch(f"/api/v1/diaries/{diary['id']}", headers=headers, json={"summary": "Alterado"})
    assert blocked.status_code == 409

    reopened = client.post(f"/api/v1/diaries/{diary['id']}/reopen", headers=headers)
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "rascunho"
    updated = client.patch(f"/api/v1/diaries/{diary['id']}", headers=headers, json={"summary": "Resumo revisado"})
    assert updated.status_code == 200
    assert updated.json()["summary"] == "Resumo revisado"


def test_diary_rejects_task_from_another_project(client, db_session):
    headers = authenticated_headers(client, db_session)
    created_client = client.post("/api/v1/clients", headers=headers, json={"name": "Cliente Projetos"}).json()
    project_one = client.post("/api/v1/projects", headers=headers, json={"client_id": created_client["id"], "name": "Projeto Um"}).json()
    project_two = client.post("/api/v1/projects", headers=headers, json={"client_id": created_client["id"], "name": "Projeto Dois"}).json()
    task = client.post("/api/v1/tasks", headers=headers, json={
        "project_id": project_two["id"], "title": "Tarefa de outro projeto", "responsible_id": None,
    }).json()
    response = client.post("/api/v1/diaries", headers=headers, json={
        "project_id": project_one["id"], "service_date": "2026-08-19", "service_type": "remoto", "task_ids": [task["id"]],
    })
    assert response.status_code == 422
