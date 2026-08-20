from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.identity import Permission, Role, User

PERMISSIONS = {
    "users.read": "Consultar usuários",
    "users.create": "Cadastrar usuários",
    "users.update": "Alterar usuários",
    "users.permissions": "Gerenciar perfis e permissões",
    "clients.read": "Consultar clientes",
    "clients.manage": "Gerenciar clientes",
    "projects.read": "Consultar projetos",
    "projects.manage": "Gerenciar projetos",
    "diaries.read": "Consultar diários",
    "diaries.create": "Criar diários",
    "diaries.update": "Alterar diários",
    "diaries.finalize": "Finalizar diários",
    "diaries.reopen": "Reabrir diários",
    "tasks.read": "Consultar tarefas",
    "tasks.create": "Criar tarefas",
    "tasks.update": "Alterar tarefas",
    "tasks.assign": "Atribuir tarefas",
    "reports.read": "Consultar relatórios",
    "audit.read": "Consultar auditoria",
    "settings.manage": "Gerenciar configurações",
}

ROLE_PERMISSIONS = {
    "administrador": set(PERMISSIONS),
    "implantador": {
        "clients.read", "projects.read", "diaries.read", "diaries.create",
        "diaries.update", "diaries.finalize", "tasks.read", "tasks.create", "tasks.update",
    },
    "coordenador": {
        "users.read", "clients.read", "clients.manage", "projects.read", "projects.manage",
        "diaries.read", "diaries.create", "diaries.update", "diaries.finalize", "diaries.reopen",
        "tasks.read", "tasks.create", "tasks.update", "tasks.assign", "reports.read",
    },
    "gestor": {"clients.read", "projects.read", "diaries.read", "tasks.read", "reports.read"},
}

ROLE_NAMES = {
    "administrador": "Administrador",
    "implantador": "Implantador",
    "coordenador": "Coordenador de implantação",
    "gestor": "Gestor",
}


def seed() -> None:
    with SessionLocal() as db:
        permission_map: dict[str, Permission] = {}
        for code, description in PERMISSIONS.items():
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(code=code, description=description)
                db.add(permission)
            permission_map[code] = permission
        db.flush()

        roles: dict[str, Role] = {}
        for code, name in ROLE_NAMES.items():
            role = db.scalar(select(Role).where(Role.code == code))
            if role is None:
                role = Role(code=code, name=name, description=f"Perfil padrão: {name}")
                db.add(role)
            role.permissions = [permission_map[item] for item in sorted(ROLE_PERMISSIONS[code])]
            roles[code] = role
        db.flush()

        admin_email = settings.initial_admin_email.lower()
        admin = db.scalar(select(User).where(User.email == admin_email))
        if admin is None:
            admin = User(
                name=settings.initial_admin_name,
                email=admin_email,
                password_hash=hash_password(settings.initial_admin_password),
                must_change_password=True,
                roles=[roles["administrador"]],
            )
            db.add(admin)
        db.commit()


if __name__ == "__main__":
    seed()

