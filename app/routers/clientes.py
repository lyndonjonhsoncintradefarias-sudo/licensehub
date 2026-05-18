from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.models import Cliente, Usuario
from app.schemas.schemas import ClienteCreate, ClienteUpdate, ClienteOut
from app.services.auth_service import usuario_atual

router = APIRouter(prefix="/clientes", tags=["Clientes"])
Auth = Depends(usuario_atual)


@router.get("/", response_model=List[ClienteOut])
def listar(
    busca: Optional[str] = None,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    q = db.query(Cliente).filter(Cliente.ativo == True)
    if busca:
        q = q.filter(Cliente.nome.ilike(f"%{busca}%"))
    return q.order_by(Cliente.nome).all()


@router.get("/{id}", response_model=ClienteOut)
def obter(id: int, db: Session = Depends(get_db), _: Usuario = Auth):
    c = db.query(Cliente).filter(Cliente.id == id).first()
    if not c:
        raise HTTPException(404, "Cliente não encontrado")
    return c


@router.post("/", response_model=ClienteOut, status_code=201)
def criar(data: ClienteCreate, db: Session = Depends(get_db), _: Usuario = Auth):
    cliente = Cliente(**data.model_dump())
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return cliente


@router.put("/{id}", response_model=ClienteOut)
def atualizar(
    id: int, data: ClienteUpdate,
    db: Session = Depends(get_db), _: Usuario = Auth,
):
    c = db.query(Cliente).filter(Cliente.id == id).first()
    if not c:
        raise HTTPException(404, "Cliente não encontrado")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/{id}", status_code=204)
def desativar(id: int, db: Session = Depends(get_db), _: Usuario = Auth):
    c = db.query(Cliente).filter(Cliente.id == id).first()
    if not c:
        raise HTTPException(404, "Cliente não encontrado")
    c.ativo = False
    db.commit()
