"""
Execute UMA VEZ para criar o usuário administrador:
  python scripts/seed.py

Você pode alterar nome, email e senha abaixo antes de rodar.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database import SessionLocal, engine, Base
from app.models.models import Usuario
from app.services.auth_service import hash_senha

# ── Configure aqui ──────────────────────────────────────────
ADMIN_NOME  = "Administrador"
ADMIN_EMAIL = "admin@seudominio.com"
ADMIN_SENHA = "troque-esta-senha-123"
# ────────────────────────────────────────────────────────────

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(Usuario).filter(Usuario.email == ADMIN_EMAIL).first():
    print(f"Usuário '{ADMIN_EMAIL}' já existe. Nada feito.")
else:
    u = Usuario(
        nome=ADMIN_NOME,
        email=ADMIN_EMAIL,
        senha_hash=hash_senha(ADMIN_SENHA),
    )
    db.add(u)
    db.commit()
    print(f"✅ Admin criado!")
    print(f"   E-mail: {ADMIN_EMAIL}")
    print(f"   Senha:  {ADMIN_SENHA}")
    print(f"\n⚠️  Troque a senha em produção!")

db.close()
