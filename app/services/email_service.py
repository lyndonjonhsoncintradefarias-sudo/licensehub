import httpx
from datetime import datetime
from app.config import get_settings

settings = get_settings()


def _html_alerta(nome: str, chave: str, tipo: str, dias: int, valor: float, pix: str) -> str:
    if dias <= 0:
        titulo = "Sua licença expirou hoje!"
        cor = "#ef4444"
        emoji = "🔴"
        msg = "Renove agora para recuperar o acesso ao sistema."
    elif dias <= 7:
        titulo = f"Sua licença expira em {dias} dia(s)!"
        cor = "#ef4444"
        emoji = "⚠️"
        msg = "Não perca o acesso — renove agora mesmo."
    else:
        titulo = f"Aviso: sua licença vence em {dias} dias"
        cor = "#f59e0b"
        emoji = "📋"
        msg = "Renove com antecedência e evite interrupções."

    return f"""
<div style="font-family:sans-serif;max-width:540px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;border:1px solid #e5e7eb">
  <div style="background:{cor};padding:28px 32px">
    <h1 style="color:#fff;margin:0;font-size:20px">{emoji} {titulo}</h1>
  </div>
  <div style="padding:28px 32px">
    <p style="color:#374151;margin:0 0 16px">Olá, <strong>{nome}</strong>!</p>
    <p style="color:#374151;margin:0 0 20px">{msg}</p>
    <div style="background:#f9fafb;border-radius:8px;padding:16px;margin-bottom:20px;border:1px solid #e5e7eb">
      <div style="display:flex;justify-content:space-between;margin-bottom:8px">
        <span style="color:#6b7280;font-size:13px">Licença</span>
        <strong style="font-family:monospace;color:#1f2937">{chave}</strong>
      </div>
      <div style="display:flex;justify-content:space-between;margin-bottom:8px">
        <span style="color:#6b7280;font-size:13px">Plano</span>
        <strong style="color:#1f2937">{tipo.capitalize()}</strong>
      </div>
      <div style="display:flex;justify-content:space-between">
        <span style="color:#6b7280;font-size:13px">Valor da renovação</span>
        <strong style="color:#1f2937">R$ {valor:,.2f}</strong>
      </div>
    </div>
    <div style="background:#f0fdf4;border-radius:8px;padding:16px;border:1px solid #bbf7d0">
      <p style="color:#166534;font-weight:600;margin:0 0 6px">💚 Chave Pix para pagamento:</p>
      <p style="font-family:monospace;font-size:15px;color:#14532d;margin:0;word-break:break-all">{pix}</p>
      <p style="color:#166534;font-size:12px;margin:8px 0 0">Beneficiário: {settings.pix_beneficiario}</p>
    </div>
    <p style="color:#9ca3af;font-size:12px;margin:20px 0 0">
      Após o pagamento, envie o comprovante por WhatsApp ou responda este e-mail.
    </p>
  </div>
</div>"""


def _html_confirmacao(nome: str, chave: str, tipo: str, novo_vencimento: datetime) -> str:
    data = novo_vencimento.strftime("%d/%m/%Y")
    return f"""
<div style="font-family:sans-serif;max-width:540px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;border:1px solid #e5e7eb">
  <div style="background:#22c55e;padding:28px 32px">
    <h1 style="color:#fff;margin:0;font-size:20px">✅ Licença renovada com sucesso!</h1>
  </div>
  <div style="padding:28px 32px">
    <p style="color:#374151;margin:0 0 16px">Olá, <strong>{nome}</strong>! Obrigado pelo pagamento.</p>
    <div style="background:#f9fafb;border-radius:8px;padding:16px;border:1px solid #e5e7eb">
      <div style="display:flex;justify-content:space-between;margin-bottom:8px">
        <span style="color:#6b7280;font-size:13px">Licença</span>
        <strong style="font-family:monospace">{chave}</strong>
      </div>
      <div style="display:flex;justify-content:space-between">
        <span style="color:#6b7280;font-size:13px">Válida até</span>
        <strong style="color:#16a34a">{data}</strong>
      </div>
    </div>
    <p style="color:#374151;margin:16px 0 0">Qualquer dúvida, estamos à disposição. Bom uso! 🚀</p>
  </div>
</div>"""


async def enviar_alerta(
    email: str, nome: str, chave: str, tipo: str,
    dias: int, valor: float,
) -> bool:
    assunto = (
        f"🔴 Sua licença expirou!" if dias <= 0
        else f"⚠️ Licença expira em {dias} dia(s)!" if dias <= 7
        else f"📋 Aviso de vencimento — {dias} dias"
    )
    return await _enviar(
        email, assunto,
        _html_alerta(nome, chave, tipo, dias, valor, settings.pix_chave)
    )


async def enviar_confirmacao_renovacao(
    email: str, nome: str, chave: str, tipo: str, novo_vencimento: datetime
) -> bool:
    data = novo_vencimento.strftime("%d/%m/%Y")
    return await _enviar(
        email, f"✅ Licença renovada até {data}",
        _html_confirmacao(nome, chave, tipo, novo_vencimento)
    )


async def _enviar(email: str, assunto: str, html: str) -> bool:
    if not settings.resend_api_key:
        print(f"[EMAIL SIMULADO] Para: {email} | {assunto}")
        return True

    async with httpx.AsyncClient() as client:
        r = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": f"{settings.email_from_name} <{settings.email_from}>",
                "to": [email],
                "subject": assunto,
                "html": html,
            },
            timeout=10,
        )
    return r.status_code == 200
