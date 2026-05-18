from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Enum, Text
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


# ─── Enums ────────────────────────────────────────────────────

class TipoLicenca(str, enum.Enum):
    mensal = "mensal"
    anual = "anual"


class StatusLicenca(str, enum.Enum):
    ativa = "ativa"
    atencao = "atencao"     # 8–30 dias para vencer
    critica = "critica"     # 1–7 dias para vencer
    expirada = "expirada"
    cancelada = "cancelada"


class StatusCobranca(str, enum.Enum):
    pendente = "pendente"
    pago = "pago"
    atrasado = "atrasado"
    cancelado = "cancelado"


class MetodoPagamento(str, enum.Enum):
    pix = "pix"
    boleto = "boleto"


class CanalDisparo(str, enum.Enum):
    email = "email"
    whatsapp = "whatsapp"


class StatusDisparo(str, enum.Enum):
    enviado = "enviado"
    falhou = "falhou"


# ─── Usuário (admin do sistema) ───────────────────────────────

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True)
    nome = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False, unique=True)
    senha_hash = Column(String(300), nullable=False)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


# ─── Cliente ──────────────────────────────────────────────────

class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True)
    nome = Column(String(200), nullable=False)
    documento = Column(String(20))          # CNPJ ou CPF
    whatsapp = Column(String(20))
    email = Column(String(200))
    cidade = Column(String(100))
    estado = Column(String(2))
    observacoes = Column(Text)
    ativo = Column(Boolean, default=True)

    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), onupdate=func.now())

    licencas = relationship("Licenca", back_populates="cliente",
                            order_by="Licenca.criado_em.desc()")


# ─── Licença ──────────────────────────────────────────────────

class Licenca(Base):
    __tablename__ = "licencas"

    id = Column(Integer, primary_key=True)
    chave = Column(String(30), unique=True, nullable=False)   # LIC-2025-047
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    tipo = Column(Enum(TipoLicenca), nullable=False)
    valor = Column(Float, nullable=False)

    inicio = Column(DateTime(timezone=True), nullable=False)
    vencimento = Column(DateTime(timezone=True), nullable=False)
    status = Column(Enum(StatusLicenca), default=StatusLicenca.ativa)

    observacoes = Column(Text)

    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), onupdate=func.now())

    cliente = relationship("Cliente", back_populates="licencas")
    cobrancas = relationship("Cobranca", back_populates="licenca",
                             order_by="Cobranca.criado_em.desc()")
    disparos = relationship("Disparo", back_populates="licenca",
                            order_by="Disparo.criado_em.desc()")


# ─── Cobrança ─────────────────────────────────────────────────

class Cobranca(Base):
    __tablename__ = "cobrancas"

    id = Column(Integer, primary_key=True)
    licenca_id = Column(Integer, ForeignKey("licencas.id"), nullable=False)
    descricao = Column(String(300))
    valor = Column(Float, nullable=False)
    vencimento = Column(DateTime(timezone=True), nullable=False)
    metodo = Column(Enum(MetodoPagamento), default=MetodoPagamento.pix)
    status = Column(Enum(StatusCobranca), default=StatusCobranca.pendente)

    pago_em = Column(DateTime(timezone=True))
    comprovante = Column(Text)       # descrição ou referência do pagamento
    observacoes = Column(Text)

    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    licenca = relationship("Licenca", back_populates="cobrancas")


# ─── Disparo de alerta ────────────────────────────────────────

class Disparo(Base):
    __tablename__ = "disparos"

    id = Column(Integer, primary_key=True)
    licenca_id = Column(Integer, ForeignKey("licencas.id"), nullable=False)
    canal = Column(Enum(CanalDisparo), nullable=False)
    destinatario = Column(String(200), nullable=False)
    assunto = Column(String(300))
    mensagem = Column(Text)
    dias_para_vencer = Column(Integer)
    status = Column(Enum(StatusDisparo), default=StatusDisparo.enviado)
    erro = Column(Text)

    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    licenca = relationship("Licenca", back_populates="disparos")
