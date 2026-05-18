from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers.auth import router as auth_router
from app.routers.clientes import router as clientes_router
from app.routers.licencas import router as licencas_router
from app.routers.outros import (
    cobrancas_router, disparos_router, dashboard_router
)

# Cria as tabelas no banco na primeira execução
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LicenseHub API",
    description="""
## API de controle de licenças vendidas

Gerencie clientes, licenças (mensal/anual), cobranças (Pix/boleto)
e alertas automáticos de vencimento por WhatsApp e e-mail.

### Fluxo básico
1. `POST /auth/setup` → cria seu usuário admin (só na primeira vez)
2. `POST /auth/login` → obtém o token JWT
3. Use o token no cabeçalho: `Authorization: Bearer <token>`
4. Cadastre clientes → crie licenças → confirme cobranças

### Alertas automáticos
O worker Celery verifica vencimentos todo dia às **08:00 (BRT)**
e dispara alertas 30, 15, 7, 3, 1 dia(s) antes e no vencimento.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Em produção: coloque só o domínio do seu frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(clientes_router)
app.include_router(licencas_router)
app.include_router(cobrancas_router)
app.include_router(disparos_router)
app.include_router(dashboard_router)


@app.get("/health", tags=["Sistema"])
def health():
    return {"status": "ok", "versao": "1.0.0"}
