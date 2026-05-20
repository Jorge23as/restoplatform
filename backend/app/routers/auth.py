from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import verify_password, create_access_token, hash_password
from app.models import Usuario, Rol
from app.schemas import UsuarioCreate, Token, UsuarioOut
from app.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/registro", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def registro(data: UsuarioCreate, db: Session = Depends(get_db)):
    """Registro público (solo crea clientes)"""
    if db.scalar(select(Usuario).where(Usuario.email == data.email)):
        raise HTTPException(400, "Email ya registrado")
    if db.scalar(select(Usuario).where(Usuario.rut == data.rut)):
        raise HTTPException(400, "RUT ya registrado")

    user = Usuario(
        rut=data.rut,
        email=data.email,
        nombre=data.nombre,
        password_hash=hash_password(data.password),
        rol=Rol.CLIENTE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(Usuario).where(Usuario.email == form.username))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Credenciales inválidas")
    if user.baneado:
        raise HTTPException(403, "Cuenta baneada")
    if not user.activo:
        raise HTTPException(403, "Cuenta inactiva")

    token = create_access_token({"sub": str(user.id), "rol": user.rol.value})
    return Token(
        access_token=token,
        rol=user.rol.value,
        user_id=user.id,
        nombre=user.nombre,
    )


@router.get("/me", response_model=UsuarioOut)
def me(user: Usuario = Depends(get_current_user)):
    return user
