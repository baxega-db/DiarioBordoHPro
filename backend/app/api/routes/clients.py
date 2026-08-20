from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions, scope_clients
from app.db.session import get_db
from app.models.identity import AuditLog, User
from app.models.operations import Client, ClientContact
from app.schemas.operations import ClientContactCreate, ClientContactResponse, ClientContactUpdate, ClientCreate, ClientResponse, ClientUpdate

router = APIRouter()
OPEN_TASK_STATUSES = {"aberta", "em_andamento", "aguardando", "bloqueada"}


def get_client_or_404(db: Session, client_id: int, current_user: User) -> Client:
    query = scope_clients(select(Client).where(Client.id == client_id), current_user)
    client = db.scalar(query.execution_options(populate_existing=True))
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")
    return client


def serialize_client(client: Client) -> ClientResponse:
    data = ClientResponse.model_validate(client).model_dump()
    data["contacts"] = [contact for contact in data["contacts"] if contact["is_active"]]
    data["project_count"] = sum(project.is_active for project in client.projects)
    data["open_task_count"] = sum(task.status in OPEN_TASK_STATUSES for project in client.projects if project.is_active for task in project.tasks)
    return ClientResponse(**data)


@router.get("", response_model=list[ClientResponse])
def list_clients(search: str | None = Query(default=None, max_length=120), include_inactive: bool = False, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.read"))):
    query = scope_clients(select(Client), current_user).order_by(Client.name)
    if not include_inactive:
        query = query.where(Client.is_active.is_(True))
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Client.name.ilike(term), Client.trade_name.ilike(term), Client.document.ilike(term)))
    return [serialize_client(client) for client in db.scalars(query).unique()]


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(client_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.read"))):
    return serialize_client(get_client_or_404(db, client_id, current_user))


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(payload: ClientCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    document = payload.document.strip() if payload.document else None
    if document and db.scalar(select(Client.id).where(Client.document == document)):
        raise HTTPException(status_code=409, detail="Já existe um cliente com este documento")
    data = payload.model_dump()
    data.update(name=payload.name.strip(), document=document, state=payload.state.upper() if payload.state else None)
    client = Client(**data)
    db.add(client); db.flush()
    db.add(AuditLog(user_id=current_user.id, action="clients.create", entity="clientes", record_id=str(client.id), new_values={"name": client.name, "document": document}, ip_address=request.client.host if request.client else None))
    client_id = client.id; db.commit()
    return serialize_client(get_client_or_404(db, client_id, current_user))


@router.patch("/{client_id}", response_model=ClientResponse)
def update_client(client_id: int, payload: ClientUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    client = get_client_or_404(db, client_id, current_user)
    data = payload.model_dump(exclude_unset=True)
    if "document" in data and data["document"]:
        data["document"] = data["document"].strip()
        if db.scalar(select(Client.id).where(Client.document == data["document"], Client.id != client_id)):
            raise HTTPException(status_code=409, detail="Já existe um cliente com este documento")
    if data.get("name"):
        data["name"] = data["name"].strip()
    if data.get("state"):
        data["state"] = data["state"].upper()
    for key, value in data.items():
        setattr(client, key, value)
    db.add(AuditLog(user_id=current_user.id, action="clients.update", entity="clientes", record_id=str(client.id), new_values={key: str(value) if value is not None else None for key, value in data.items()}, ip_address=request.client.host if request.client else None))
    db.commit()
    return serialize_client(get_client_or_404(db, client.id, current_user))


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_client(client_id: int, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    client = get_client_or_404(db, client_id, current_user); client.is_active = False
    db.add(AuditLog(user_id=current_user.id, action="clients.deactivate", entity="clientes", record_id=str(client.id), ip_address=request.client.host if request.client else None)); db.commit()


@router.post("/{client_id}/contacts", response_model=ClientContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(client_id: int, payload: ClientContactCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    client = get_client_or_404(db, client_id, current_user)
    if payload.is_primary:
        for current in client.contacts: current.is_primary = False
    contact = ClientContact(client_id=client.id, **payload.model_dump())
    db.add(contact); db.commit(); db.refresh(contact)
    return contact


@router.patch("/{client_id}/contacts/{contact_id}", response_model=ClientContactResponse)
def update_contact(client_id: int, contact_id: int, payload: ClientContactUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    client = get_client_or_404(db, client_id, current_user)
    contact = next((item for item in client.contacts if item.id == contact_id), None)
    if contact is None: raise HTTPException(status_code=404, detail="Contato não encontrado")
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_primary"):
        for current in client.contacts: current.is_primary = current.id == contact.id
    for key, value in data.items(): setattr(contact, key, value)
    db.commit(); db.refresh(contact)
    return contact


@router.delete("/{client_id}/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_contact(client_id: int, contact_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("clients.manage"))):
    client = get_client_or_404(db, client_id, current_user)
    contact = next((item for item in client.contacts if item.id == contact_id), None)
    if contact is None: raise HTTPException(status_code=404, detail="Contato não encontrado")
    contact.is_active = False; contact.is_primary = False; db.commit()
