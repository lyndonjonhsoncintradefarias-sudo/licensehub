from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime
from typing import Optional, List
from app.models.models import (
    TipoLicenca, StatusLicenca, StatusCobranca,
    MetodoPagamento, CanalDisparo, StatusDisparo
)


# ─── Auth ─────────────────────────────────────────────────────

class LoginIn(BaseModel):
    email: EmailStr
    senha: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UsuarioOut(BaseModel):
    id: int
    nome: str
    email: str
    class Config:
        from_attributes = True


# ─── Cliente ─────────────────────────────────────────────────

class ClienteCreate(BaseModel):
    nome: str
    documento: Optional[str] = None
    whatsapp: Optional[str] = None
    email: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    observacoes: Optional[str] = None

class ClienteUpdate(ClienteCreate):
    pass

class ClienteOut(BaseModel):
    id: int
    nome: str
    documento: Optional[str]
    whatsapp: Optional[str]
    email: Optional[str]
    cidade: Optional[str]
    estado: Optional[str]
    ativo: bool
    criado_em: datetime
    class Config:
        from_attributes = True


# ─── Licença ─────────────────────────────────────────────────

class LicencaCreate(BaseModel):
    cliente_id: int
    tipo: TipoLicenca
    inicio: datetime
    observacoes: Optional[str] = None

class LicencaRenovar(BaseModel):
    tipo: TipoLicenca
    metodo_pagamento: MetodoPagamento = MetodoPagamento.pix
    observacoes: Optional[str] = None

class LicencaOut(BaseModel):
    id: int
    chave: str
    tipo: TipoLicenca
    valor: float
    inicio: datetime
    vencimento: datetime
    status: StatusLicenca
    dias_para_vencer: Optional[int] = None
    observacoes: Optional[str]
    criado_em: datetime
    cliente: ClienteOut
    class Config:
        from_attributes = True

class LicencaResumo(BaseModel):
    """Versão enxuta para listagens."""
    id: int
    chave: str
    tipo: TipoLicenca
    valor: float
    vencimento: datetime
    status: StatusLicenca
    dias_para_vencer: Optional[int] = None
    cliente_nome: str
    cliente_whatsapp: Optional[str]
    class Config:
        from_attributes = True


# ─── Cobrança ─────────────────────────────────────────────────

class CobrancaCreate(BaseModel):
    licenca_id: int
    descricao: Optional[str] = None
    valor: float
    vencimento: datetime
    metodo: MetodoPagamento = MetodoPagamento.pix
    observacoes: Optional[str] = None

class CobrancaConfirmar(BaseModel):
    comprovante: Optional[str] = None
    observacoes: Optional[str] = None

class CobrancaOut(BaseModel):
    id: int
    licenca_id: int
    descricao: Optional[str]
    valor: float
    vencimento: datetime
    metodo: MetodoPagamento
    status: StatusCobranca
    pago_em: Optional[datetime]
    comprovante: Optional[str]
    criado_em: datetime
    class Config:
        from_attributes = True


# ─── Disparo ─────────────────────────────────────────────────

class DisparoManual(BaseModel):
    licenca_id: int
    canal: CanalDisparo
    mensagem_extra: Optional[str] = None

class DisparoOut(BaseModel):
    id: int
    licenca_id: int
    canal: CanalDisparo
    destinatario: str
    assunto: Optional[str]
    dias_para_vencer: Optional[int]
    status: StatusDisparo
    criado_em: datetime
    class Config:
        from_attributes = True


# ─── Dashboard ────────────────────────────────────────────────

class DashboardOut(BaseModel):
    licencas_ativas: int
    expirando_30d: int
    expirando_7d: int
    expiradas: int
    receita_mes: float
    cobrancas_abertas: int
    valor_cobrancas_abertas: float
    total_clientes: int
