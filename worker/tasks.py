"""
Worker de alertas automáticos.

Como rodar (em terminal separado da API):
  celery -A worker.tasks worker --beat --loglevel=info

Ele vai disparar alertas automaticamente todo dia às 08:00 (horário de Brasília).
"""
import asyncio
from datetime import datetime, timezone, timedelta
from celery import Celery
from celery.schedules import crontab

from app.config import get_settings
from app.database import SessionLocal
from app.models.models import (
    Licenca, Disparo, StatusLicenca,
    CanalDisparo, StatusDisparo
)
from app.services.licenca_service import dias_para_vencer, atualizar_todos_status
from app.services import email_service, whatsapp_service

settings = get_settings()

celery_app = Celery(
    "licensehub",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.timezone = "America/Sao_Paulo"
celery_app.conf.beat_schedule = {
    "alertas-diarios": {
        "task": "worker.tasks.disparar_alertas_diarios",
        "schedule": crontab(hour=8, minute=0),
    },
    "atualizar-status": {
        "task": "worker.tasks.atualizar_status_diario",
        "schedule": crontab(hour=0, minute=5),
    },
}

# Dias que disparam alerta (configurável)
GATILHOS_DIAS = [30, 15, 7, 3, 1, 0]


def _ja_enviou_hoje(db, licenca_id: int, canal: CanalDisparo, dias: int) -> bool:
    hoje = datetime.now(timezone.utc).date()
    return db.query(Disparo).filter(
        Disparo.licenca_id == licenca_id,
        Disparo.canal == canal,
        Disparo.dias_para_vencer == dias,
        Disparo.criado_em >= datetime(hoje.year, hoje.month, hoje.day, tzinfo=timezone.utc),
        Disparo.status == StatusDisparo.enviado,
    ).first() is not None


def _registrar(db, licenca_id, canal, destinatario, dias, ok, erro=None):
    d = Disparo(
        licenca_id=licenca_id,
        canal=canal,
        destinatario=destinatario,
        dias_para_vencer=dias,
        status=StatusDisparo.enviado if ok else StatusDisparo.falhou,
        erro=str(erro) if erro else None,
    )
    db.add(d)
    db.commit()


@celery_app.task(name="worker.tasks.disparar_alertas_diarios")
def disparar_alertas_diarios():
    db = SessionLocal()
    enviados = 0
    try:
        agora = datetime.now(timezone.utc)
        # Busca licenças que vencem nos próximos 31 dias (+ vencidas hoje)
        limite = agora + timedelta(days=31)
        licencas = db.query(Licenca).filter(
            Licenca.vencimento >= agora - timedelta(days=1),
            Licenca.vencimento <= limite,
            Licenca.status != StatusLicenca.cancelada,
        ).all()

        for lic in licencas:
            dias = dias_para_vencer(lic.vencimento)
            if dias not in GATILHOS_DIAS:
                continue

            cliente = lic.cliente

            # WhatsApp (prioridade se tiver número)
            if cliente.whatsapp:
                canal = CanalDisparo.whatsapp
                if not _ja_enviou_hoje(db, lic.id, canal, dias):
                    try:
                        ok = asyncio.run(whatsapp_service.enviar_alerta(
                            cliente.whatsapp, cliente.nome,
                            lic.chave, lic.tipo.value, dias, lic.valor
                        ))
                    except Exception as e:
                        ok = False
                        print(f"[WORKER] Erro WhatsApp {lic.chave}: {e}")
                    _registrar(db, lic.id, canal, cliente.whatsapp, dias, ok)
                    if ok:
                        enviados += 1

            # E-mail (sempre que tiver)
            if cliente.email:
                canal = CanalDisparo.email
                if not _ja_enviou_hoje(db, lic.id, canal, dias):
                    try:
                        ok = asyncio.run(email_service.enviar_alerta(
                            cliente.email, cliente.nome,
                            lic.chave, lic.tipo.value, dias, lic.valor
                        ))
                    except Exception as e:
                        ok = False
                        print(f"[WORKER] Erro e-mail {lic.chave}: {e}")
                    _registrar(db, lic.id, canal, cliente.email, dias, ok)
                    if ok:
                        enviados += 1

        print(f"[WORKER] {len(licencas)} licenças verificadas | {enviados} alertas enviados")
        return {"verificadas": len(licencas), "enviados": enviados}
    finally:
        db.close()


@celery_app.task(name="worker.tasks.atualizar_status_diario")
def atualizar_status_diario():
    db = SessionLocal()
    try:
        total = atualizar_todos_status(db)
        print(f"[WORKER] Status atualizado: {total} licenças")
        return {"atualizadas": total}
    finally:
        db.close()
