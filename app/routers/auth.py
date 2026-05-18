from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Usuario
from app.schemas.schemas import LoginIn, TokenOut, UsuarioOut
from app.services.auth_service import hash_senha, verificar_senha, criar_token, usuario_atual

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=TokenOut)
def login(dados: LoginIn, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(
        Usuario.email == dados.email, Usuario.ativo == True
    ).first()
    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
        )
    token = criar_token({"sub": usuario.email})
    return TokenOut(access_token=token)


@router.get("/me", response_model=UsuarioOut)
def me(usuario: Usuario = Depends(usuario_atual)):
    return usuario


@router.post("/setup", response_model=UsuarioOut, status_code=201)
def criar_admin(
    nome: str,
    email: str,
    senha: str,
    db: Session = Depends(get_db),
):
    """
    Cria o primeiro usuário admin.
    Só funciona se não houver nenhum usuário cadastrado ainda.
    """
    if db.query(Usuario).count() > 0:
        raise HTTPException(
            status_code=400,
            detail="Setup já realizado. Use /auth/login."
        )
    usuario = Usuario(nome=nome, email=email, senha_hash=hash_senha(senha))
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario
