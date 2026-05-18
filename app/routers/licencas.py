from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from app.database import get_db
from app.models.models import (
    Licenca, Cobranca, Disparo, Cliente, Usuario,
    StatusLicenca, StatusCobranca, MetodoPagamento, CanalDisparo, StatusDisparo
)
from app.schemas.schemas import (
    LicencaCreate, LicencaOut, LicencaRenovar, DisparoOut
)
from app.services.licenca_service import (
    gerar_chave, calcular_vencimento, valor_por_tipo,
    dias_para_vencer, calcular_status
)
from app.services import email_service, whatsapp_service
from app.services.auth_service import usuario_atual

router = APIRouter(prefix="/licencas", tags=["Licenças"])
Auth = Depends(usuario_atual)


def _enrich(lic: Licenca) -> dict:
    d = {c.key: getattr(lic, c.key) for c in lic.__table__.columns}
    d["dias_para_vencer"] = dias_para_vencer(lic.vencimento)
    d["cliente"] = lic.cliente
    return d


@router.get("/", response_model=List[LicencaOut])
def listar(
    status: Optional[str] = None,
    tipo: Optional[str] = None,
    busca: Optional[str] = None,
    expirando_dias: Optional[int] = None,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    q = db.query(Licenca).join(Cliente)
    if status:
        q = q.filter(Licenca.status == status)
    if tipo:
        q = q.filter(Licenca.tipo == tipo)
    if busca:
        q = q.filter(or_(
            Cliente.nome.ilike(f"%{busca}%"),
            Licenca.chave.ilike(f"%{busca}%"),
        ))
    if expirando_dias is not None:
        agora = datetime.now(timezone.utc)
        limite = agora + timedelta(days=expirando_dias)
        q = q.filter(Licenca.vencimento >= agora, Licenca.vencimento <= limite)

    licencas = q.order_by(Licenca.vencimento).all()
    return [_enrich(l) for l in licencas]


@router.get("/{id}", response_model=LicencaOut)
def obter(id: int, db: Session = Depends(get_db), _: Usuario = Auth):
    lic = db.query(Licenca).filter(Licenca.id == id).first()
    if not lic:
        raise HTTPException(404, "Licença não encontrada")
    return _enrich(lic)


@router.post("/", response_model=LicencaOut, status_code=201)
async def criar(
    data: LicencaCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    cliente = db.query(Cliente).filter(Cliente.id == data.cliente_id).first()
    if not cliente:
        raise HTTPException(404, "Cliente não encontrado")

    valor = valor_por_tipo(data.tipo)
    vencimento = calcular_vencimento(data.inicio, data.tipo)

    lic = Licenca(
        chave=gerar_chave(db),
        cliente_id=data.cliente_id,
        tipo=data.tipo,
        valor=valor,
        inicio=data.inicio,
        vencimento=vencimento,
        status=calcular_status(vencimento),
        observacoes=data.observacoes,
    )
    db.add(lic)

    # Cobrança inicial automática
    cobr = Cobranca(
        licenca=lic,
        descricao=f"Licença {data.tipo.value} — {lic.chave}",
        valor=valor,
        vencimento=data.inicio,
        metodo=MetodoPagamento.pix,
        status=StatusCobranca.pendente,
    )
    db.add(cobr)
    db.commit()
    db.refresh(lic)
    return _enrich(lic)


@router.post("/{id}/renovar", response_model=LicencaOut)
async def renovar(
    id: int,
    dados: LicencaRenovar,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    lic = db.query(Licenca).filter(Licenca.id == id).first()
    if not lic:
        raise HTTPException(404, "Licença não encontrada")

    base = max(lic.vencimento, datetime.now(timezone.utc))
    lic.tipo = dados.tipo
    lic.valor = valor_por_tipo(dados.tipo)
    lic.vencimento = calcular_vencimento(base, dados.tipo)
    lic.status = calcular_status(lic.vencimento)
    if dados.observacoes:
        lic.observacoes = dados.observacoes

    cobr = Cobranca(
        licenca_id=lic.id,
        descricao=f"Renovação {dados.tipo.value} — {lic.chave}",
        valor=lic.valor,
        vencimento=datetime.now(timezone.utc),
        metodo=dados.metodo_pagamento,
        status=StatusCobranca.pendente,
    )
    db.add(cobr)
    db.commit()
    db.refresh(lic)

    data_fmt = lic.vencimento.strftime("%d/%m/%Y")

    # Envia confirmações em background
    if lic.cliente.email:
        background.add_task(
            email_service.enviar_confirmacao_renovacao,
            lic.cliente.email, lic.cliente.nome,
            lic.chave, dados.tipo.value, lic.vencimento
        )
    if lic.cliente.whatsapp:
        background.add_task(
            whatsapp_service.enviar_confirmacao,
            lic.cliente.whatsapp, lic.cliente.nome,
            lic.chave, data_fmt
        )

    return _enrich(lic)


@router.post("/{id}/alertar", response_model=DisparoOut)
async def alertar_manualmente(
    id: int,
    canal: CanalDisparo,
    db: Session = Depends(get_db),
    _: Usuario = Auth,
):
    lic = db.query(Licenca).filter(Licenca.id == id).first()
    if not lic:
        raise HTTPException(404, "Licença não encontrada")

    dias = dias_para_vencer(lic.vencimento)
    ok = False
    destinatario = ""

    if canal == CanalDisparo.email and lic.cliente.email:
        destinatario = lic.cliente.email
        ok = await email_service.enviar_alerta(
            lic.cliente.email, lic.cliente.nome,
            lic.chave, lic.tipo.value, dias, lic.valor
        )
    elif canal == CanalDisparo.whatsapp and lic.cliente.whatsapp:
        destinatario = lic.cliente.whatsapp
        ok = await whatsapp_service.enviar_alerta(
            lic.cliente.whatsapp, lic.cliente.nome,
            lic.chave, lic.tipo.value, dias, lic.valor
        )
    else:
        raise HTTPException(400, "Cliente sem contato para este canal")

    disparo = Disparo(
        licenca_id=lic.id,
        canal=canal,
        destinatario=destinatario,
        dias_para_vencer=dias,
        status=StatusDisparo.enviado if ok else StatusDisparo.falhou,
    )
    db.add(disparo)
    db.commit()
    db.refresh(disparo)
    return disparo


@router.delete("/{id}", status_code=204)
def cancelar(id: int, db: Session = Depends(get_db), _: Usuario = Auth):
    lic = db.query(Licenca).filter(Licenca.id == id).first()
    if not lic:
        raise HTTPException(404, "Licença não encontrada")
    lic.status = StatusLicenca.cancelada
    db.commit()
