from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permissions
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.identity import AuditLog, Role, User
from app.models.operations import Client, Project
from app.schemas.user import PasswordChange, UserCreate, UserOption, UserResponse, UserUpdate

router = APIRouter()


def load_roles(db: Session, role_codes: list[str]) -> list[Role]:
    roles = list(db.scalars(select(Role).where(Role.code.in_(role_codes))))
    if len(roles) != len(set(role_codes)):
        raise HTTPException(status_code=422, detail="Um ou mais perfis são inválidos")
    return roles


def load_assignments(db: Session, client_ids: list[int], project_ids: list[int]) -> tuple[list[Client], list[Project]]:
    unique_client_ids = list(dict.fromkeys(client_ids))
    unique_project_ids = list(dict.fromkeys(project_ids))
    clients = list(db.scalars(select(Client).where(Client.id.in_(unique_client_ids), Client.is_active.is_(True)))) if unique_client_ids else []
    projects = list(db.scalars(select(Project).where(Project.id.in_(unique_project_ids), Project.is_active.is_(True)))) if unique_project_ids else []
    if len(clients) != len(unique_client_ids):
        raise HTTPException(status_code=422, detail="Um ou mais clientes vinculados são inválidos")
    if len(projects) != len(unique_project_ids):
        raise HTTPException(status_code=422, detail="Um ou mais projetos vinculados são inválidos")
    return clients, projects


@router.get("/options", response_model=list[UserOption])
def list_user_options(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("tasks.read")),
) -> list[User]:
    return list(db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.name)).unique())


@router.get("", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("users.read")),
) -> list[User]:
    return list(db.scalars(select(User).order_by(User.name)).unique())


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.create")),
) -> User:
    email = payload.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Já existe um usuário com este e-mail")
    roles = load_roles(db, payload.role_codes)
    clients, projects = load_assignments(db, payload.client_ids, payload.project_ids)
    user = User(
        name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), roles=roles,
        assigned_clients=clients, assigned_projects=projects,
    )
    db.add(user)
    db.flush()
    db.add(AuditLog(
        user_id=current_user.id,
        action="users.create",
        entity="usuarios",
        record_id=str(user.id),
        new_values={"name": user.name, "email": user.email, "roles": payload.role_codes, "client_ids": payload.client_ids, "project_ids": payload.project_ids},
        ip_address=request.client.host if request.client else None,
    ))
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.update")),
) -> User:
    user = db.scalar(select(User).where(User.id == user_id).execution_options(populate_existing=True))
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    fields = payload.model_fields_set
    if "email" in fields and payload.email is not None:
        email = payload.email.lower()
        if db.scalar(select(User.id).where(User.email == email, User.id != user_id)):
            raise HTTPException(status_code=409, detail="Já existe um usuário com este e-mail")
        user.email = email
    if "name" in fields and payload.name is not None:
        user.name = payload.name.strip()
    if "password" in fields and payload.password is not None:
        user.password_hash = hash_password(payload.password)
        user.must_change_password = True
    if "role_codes" in fields and payload.role_codes is not None:
        user.roles = load_roles(db, payload.role_codes)
    if "client_ids" in fields or "project_ids" in fields:
        client_ids = payload.client_ids if payload.client_ids is not None else [item.id for item in user.assigned_clients]
        project_ids = payload.project_ids if payload.project_ids is not None else [item.id for item in user.assigned_projects]
        user.assigned_clients, user.assigned_projects = load_assignments(db, client_ids, project_ids)
    if "is_active" in fields and payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(status_code=422, detail="Você não pode desativar seu próprio usuário")
        user.is_active = payload.is_active
    db.add(AuditLog(
        user_id=current_user.id, action="users.update", entity="usuarios", record_id=str(user.id),
        new_values={key: value for key, value in payload.model_dump(exclude_unset=True, exclude={"password"}).items()},
        ip_address=request.client.host if request.client else None,
    ))
    db.commit()
    db.refresh(user)
    return user


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Senha atual inválida")
    current_user.password_hash = hash_password(payload.new_password)
    current_user.must_change_password = False
    db.add(AuditLog(
        user_id=current_user.id,
        action="users.change_password",
        entity="usuarios",
        record_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    ))
    db.commit()
