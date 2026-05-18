import httpx
from app.config import get_settings

settings = get_settings()


def _numero(raw: str) -> str:
    """Normaliza para formato internacional sem + nem espaços."""
    n = "".join(filter(str.isdigit, raw))
    if not n.startswith("55"):
        n = "55" + n
    return n


def _msg_alerta(nome: str, chave: str, tipo: str, dias: int, valor: float) -> str:
    tipo_label = "mensal" if tipo == "mensal" else "anual"
    valor_fmt = f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    if dias <= 0:
        return (
            f"🔴 *{nome}*, sua licença *{chave}* expirou hoje!\n\n"
            f"Para recuperar o acesso, faça a renovação {tipo_label}:\n"
            f"💰 Valor: *{valor_fmt}*\n"
            f"💚 Pix: `{settings.pix_chave}`\n\n"
            f"Após o pagamento, envie o comprovante aqui. 🙏"
        )
    elif dias <= 7:
        return (
            f"⚠️ *{nome}*, atenção!\n\n"
            f"Sua licença *{chave}* vence em *{dias} dia(s)*.\n\n"
            f"Renove agora e não perca o acesso:\n"
            f"💰 Valor: *{valor_fmt}*\n"
            f"💚 Pix: `{settings.pix_chave}`\n\n"
            f"Envie o comprovante aqui após pagar. ✅"
        )
    else:
        return (
            f"📋 *{nome}*, lembrete de renovação!\n\n"
            f"Sua licença *{chave}* ({tipo_label}) vence em *{dias} dias*.\n\n"
            f"Quando quiser renovar:\n"
            f"💰 Valor: *{valor_fmt}*\n"
            f"💚 Pix: `{settings.pix_chave}`\n\n"
            f"Qualquer dúvida, é só chamar! 😊"
        )


def _msg_confirmacao(nome: str, chave: str, data_venc: str) -> str:
    return (
        f"✅ *{nome}*, renovação confirmada!\n\n"
        f"Sua licença *{chave}* está ativa até *{data_venc}*.\n\n"
        f"Obrigado pela confiança! Bom uso do sistema. 🚀"
    )


async def enviar_alerta(
    numero: str, nome: str, chave: str, tipo: str, dias: int, valor: float
) -> bool:
    msg = _msg_alerta(nome, chave, tipo, dias, valor)
    return await _enviar(numero, msg)


async def enviar_confirmacao(
    numero: str, nome: str, chave: str, data_vencimento: str
) -> bool:
    msg = _msg_confirmacao(nome, chave, data_vencimento)
    return await _enviar(numero, msg)


async def _enviar(numero: str, mensagem: str) -> bool:
    if not settings.zapi_instance or not settings.zapi_token:
        print(f"[WHATSAPP SIMULADO] Para: {numero}\n{mensagem}\n")
        return True

    url = f"https://api.z-api.io/instances/{settings.zapi_instance}/token/{settings.zapi_token}/send-text"
    async with httpx.AsyncClient() as client:
        r = await client.post(
            url,
            json={"phone": _numero(numero), "message": mensagem},
            timeout=15,
        )
    return r.status_code in (200, 201)
