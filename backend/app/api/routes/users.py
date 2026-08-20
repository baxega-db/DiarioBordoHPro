from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permissions
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.identity import AuditLog, Role, User
from app.schemas.user import PasswordChange, UserCreate, UserResponse

router = APIRouter()


@router.get("/options", response_model=list[UserResponse])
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
    roles = list(db.scalars(select(Role).where(Role.code.in_(payload.role_codes))))
    if len(roles) != len(set(payload.role_codes)):
        raise HTTPException(status_code=422, detail="Um ou mais perfis são inválidos")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), roles=roles)
    db.add(user)
    db.flush()
    db.add(AuditLog(
        user_id=current_user.id,
        action="users.create",
        entity="usuarios",
        record_id=str(user.id),
        new_values={"name": user.name, "email": user.email, "roles": payload.role_codes},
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
