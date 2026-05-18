# LicenseHub — Backend v2

API completa para controle de licenças vendidas manualmente (Pix/boleto),
com alertas automáticos de vencimento por WhatsApp e e-mail.

---

## Estrutura

```
licensehub-v2/
├── main.py                        # Entrada da API
├── requirements.txt
├── Dockerfile
├── .env.example                   # Copie para .env e preencha
├── app/
│   ├── config.py                  # Variáveis de ambiente
│   ├── database.py                # Conexão PostgreSQL
│   ├── models/models.py           # Tabelas do banco
│   ├── schemas/schemas.py         # Validações Pydantic
│   ├── routers/
│   │   ├── auth.py                # Login e JWT
│   │   ├── clientes.py            # CRUD de clientes
│   │   ├── licencas.py            # CRUD + renovar + alertar
│   │   └── outros.py              # Cobranças, disparos, dashboard
│   └── services/
│       ├── auth_service.py        # JWT e hashing de senha
│       ├── licenca_service.py     # Chaves, status, datas
│       ├── email_service.py       # Resend — templates HTML
│       └── whatsapp_service.py    # Z-API — mensagens formatadas
└── worker/
│   └── tasks.py                   # Celery — alertas às 08h todo dia
└── scripts/
    └── seed.py                    # Cria o admin inicial
```

---

## Instalação local (5 minutos)

```bash
# 1. Clone e instale
git clone <seu-repo> && cd licensehub-v2
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edite o .env com DATABASE_URL, SECRET_KEY, etc.

# 3. Crie o admin
python scripts/seed.py

# 4. Suba a API
uvicorn main:app --reload
# Acesse: http://localhost:8000/docs
```

### Para os alertas automáticos (terminal separado)
```bash
# Redis precisa estar rodando: redis-server
celery -A worker.tasks celery_app worker --beat --loglevel=info
```

---

## Deploy no Railway

1. Crie conta em https://railway.app
2. New Project → Deploy from GitHub
3. Adicione: **PostgreSQL** + **Redis** (New → Database)
4. Configure as variáveis de ambiente (copie do `.env.example`)
5. Railway injeta `DATABASE_URL` automaticamente
6. Para o worker: **New Service** → mesmo repo →
   Start Command: `celery -A worker.tasks celery_app worker --beat`

---

## Endpoints principais

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/auth/setup` | Cria admin (só uma vez) |
| POST | `/auth/login` | Login → retorna JWT |
| GET | `/dashboard` | Métricas gerais |
| GET | `/clientes` | Listar clientes |
| POST | `/clientes` | Cadastrar cliente |
| GET | `/licencas` | Listar licenças (filtros: status, tipo, busca, expirando_dias) |
| POST | `/licencas` | Criar licença + cobrança automática |
| POST | `/licencas/{id}/renovar` | Renovar + gerar cobrança + enviar confirmação |
| POST | `/licencas/{id}/alertar?canal=whatsapp` | Disparo manual |
| GET | `/cobrancas` | Listar cobranças |
| POST | `/cobrancas/{id}/confirmar` | Confirmar recebimento (Pix/boleto) |
| GET | `/disparos` | Histórico de alertas enviados |
| GET | `/docs` | Documentação interativa (Swagger) |

---

## Alertas automáticos

O worker dispara nos dias: **30, 15, 7, 3, 1** antes do vencimento e **no dia**.
- Se o cliente tiver WhatsApp → envia por WhatsApp
- Se tiver e-mail → envia por e-mail
- Proteção contra duplicatas (não reenvia o mesmo alerta no mesmo dia)

---

## Serviços necessários

| Serviço | Uso | Custo |
|---------|-----|-------|
| [Railway](https://railway.app) | Hospedagem API + banco + worker | ~US$ 5/mês |
| [Resend](https://resend.com) | E-mails | Grátis até 3.000/mês |
| [Z-API](https://z-api.io) | WhatsApp | ~R$ 60/mês |
