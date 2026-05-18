import random
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.models import Licenca, StatusLicenca, TipoLicenca
from app.config import get_settings

settings = get_settings()


def gerar_chave(db: Session) -> str:
    ano = datetime.now().year
    while True:
        num = random.randint(1, 9999)
        chave = f"LIC-{ano}-{num:04d}"
        if not db.query(Licenca).filter(Licenca.chave == chave).first():
            return chave


def calcular_vencimento(inicio: datetime, tipo: TipoLicenca) -> datetime:
    if tipo == TipoLicenca.mensal:
        return inicio + timedelta(days=30)
    else:
        return inicio + timedelta(days=365)


def valor_por_tipo(tipo: TipoLicenca) -> float:
    return settings.preco_mensal if tipo == TipoLicenca.mensal else settings.preco_anual


def dias_para_vencer(vencimento: datetime) -> int:
    agora = datetime.now(timezone.utc)
    if vencimento.tzinfo is None:
        vencimento = vencimento.replace(tzinfo=timezone.utc)
    return (vencimento - agora).days


def calcular_status(vencimento: datetime) -> StatusLicenca:
    dias = dias_para_vencer(vencimento)
    if dias < 0:
        return StatusLicenca.expirada
    if dias <= 7:
        return StatusLicenca.critica
    if dias <= 30:
        return StatusLicenca.atencao
    return StatusLicenca.ativa


def atualizar_todos_status(db: Session) -> int:
    licencas = db.query(Licenca).filter(
        Licenca.status != StatusLicenca.cancelada
    ).all()
    for lic in licencas:
        lic.status = calcular_status(lic.vencimento)
    db.commit()
    return len(licencas)
