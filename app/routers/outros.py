from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from app.database import get_db
from app.models.models import (
    Cobranca, Licenca, Cliente, Disparo, Usuario,
    StatusCobranca, StatusLicenca, StatusDisparo
)
from app.schemas.schemas import (
    CobrancaCreate, CobrancaOut, CobrancaConfirmar, DashboardOut, DisparoOut
)
from app.services.auth_service import usuario_atual

# ─── Cobranças ────────────────────────────────────────────────

cobrancas_router = APIRouter(prefix="/cobrancas", tags=["Cobranças"])
Auth = Depends(usuario_atual)


@cobrancas_router.get("/", response_model=List[CobrancaOut])
def listar(
    status: Optional[str] = None,
    licenca_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    q = db.query(Cobranca)
    if status:
        q = q.filter(Cobranca.status == status)
    if licenca_id:
        q = q.filter(Cobranca.licenca_id == licenca_id)
    return q.order_by(Cobranca.vencimento.desc()).all()


@cobrancas_router.post("/", response_model=CobrancaOut, status_code=201)
def criar(data: CobrancaCreate, db: Session = Depends(get_db), _: Usuario = Auth):
    cobr = Cobranca(**data.model_dump())
    db.add(cobr)
    db.commit()
    db.refresh(cobr)
    return cobr


@cobrancas_router.post("/{id}/confirmar", response_model=CobrancaOut)
def confirmar_pagamento(
    id: int,
    dados: CobrancaConfirmar,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    cobr = db.query(Cobranca).filter(Cobranca.id == id).first()
    if not cobr:
        raise HTTPException(404, "Cobrança não encontrada")
    if cobr.status == StatusCobranca.pago:
        raise HTTPException(400, "Cobrança já confirmada")

    cobr.status = StatusCobranca.pago
    cobr.pago_em = datetime.now(timezone.utc)
    cobr.comprovante = dados.comprovante
    cobr.observacoes = dados.observacoes
    db.commit()
    db.refresh(cobr)
    return cobr


@cobrancas_router.post("/{id}/cancelar", response_model=CobrancaOut)
def cancelar(id: int, db: Session = Depends(get_db), _: Usuario = Auth):
    cobr = db.query(Cobranca).filter(Cobranca.id == id).first()
    if not cobr:
        raise HTTPException(404, "Cobrança não encontrada")
    cobr.status = StatusCobranca.cancelado
    db.commit()
    db.refresh(cobr)
    return cobr


# ─── Disparos ────────────────────────────────────────────────

disparos_router = APIRouter(prefix="/disparos", tags=["Alertas"])


@disparos_router.get("/", response_model=List[DisparoOut])
def listar_disparos(
    licenca_id: Optional[int] = None,
    canal: Optional[str] = None,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    q = db.query(Disparo)
    if licenca_id:
        q = q.filter(Disparo.licenca_id == licenca_id)
    if canal:
        q = q.filter(Disparo.canal == canal)
    return q.order_by(Disparo.criado_em.desc()).limit(200).all()


# ─── Dashboard ───────────────────────────────────────────────

dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@dashboard_router.get("/", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), _: Usuario = Auth):
    agora = datetime.now(timezone.utc)
    d30 = agora + timedelta(days=30)
    d7 = agora + timedelta(days=7)
    mes_inicio = agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    ativas = db.query(func.count(Licenca.id)).filter(
        Licenca.status.in_([StatusLicenca.ativa, StatusLicenca.atencao, StatusLicenca.critica])
    ).scalar() or 0

    exp_30 = db.query(func.count(Licenca.id)).filter(
        Licenca.vencimento >= agora, Licenca.vencimento <= d30,
        Licenca.status != StatusLicenca.cancelada,
    ).scalar() or 0

    exp_7 = db.query(func.count(Licenca.id)).filter(
        Licenca.vencimento >= agora, Licenca.vencimento <= d7,
        Licenca.status != StatusLicenca.cancelada,
    ).scalar() or 0

    expiradas = db.query(func.count(Licenca.id)).filter(
        Licenca.status == StatusLicenca.expirada
    ).scalar() or 0

    receita = db.query(func.sum(Cobranca.valor)).filter(
        Cobranca.status == StatusCobranca.pago,
        Cobranca.pago_em >= mes_inicio,
    ).scalar() or 0.0

    abertas = db.query(Cobranca).filter(
        Cobranca.status == StatusCobranca.pendente
    ).all()

    total_clientes = db.query(func.count(Cliente.id)).filter(
        Cliente.ativo == True
    ).scalar() or 0

    return DashboardOut(
        licencas_ativas=ativas,
        expirando_30d=exp_30,
        expirando_7d=exp_7,
        expiradas=expiradas,
        receita_mes=receita,
        cobrancas_abertas=len(abertas),
        valor_cobrancas_abertas=sum(c.valor for c in abertas),
        total_clientes=total_clientes,
    )
