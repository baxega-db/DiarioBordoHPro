from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.identity import User
from app.models.operations import Client, Project

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise credentials_error
    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise credentials_error
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise credentials_error
    return user


def require_permissions(*permission_codes: str) -> Callable:
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        missing = set(permission_codes) - current_user.permission_codes
        if missing:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso não autorizado")
        return current_user
    return dependency


def scope_clients(query, current_user: User):
    if not current_user.is_implantador:
        return query
    project_client_ids = select(Project.client_id).where(or_(
        Project.coordinator_id == current_user.id,
        Project.assigned_users.any(User.id == current_user.id),
    ))
    return query.where(or_(
        Client.assigned_users.any(User.id == current_user.id),
        Client.id.in_(project_client_ids),
    ))


def scope_projects(query, current_user: User):
    if not current_user.is_implantador:
        return query
    return query.where(or_(
        Project.coordinator_id == current_user.id,
        Project.assigned_users.any(User.id == current_user.id),
        Project.client.has(Client.assigned_users.any(User.id == current_user.id)),
    ))


def can_access_project(db: Session, current_user: User, project_id: int) -> bool:
    return db.scalar(scope_projects(select(Project.id).where(Project.id == project_id), current_user)) is not None
