from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import hash_password
from app.deps import require_admin
from app.models import Usuario, Sede, Mesa, Rol
from app.schemas import (
    UsuarioOut, UsuarioAdminCreate, UsuarioUpdate,
    SedeCreate, SedeOut, MesaCreate, MesaOut,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# ============ USUARIOS ============
@router.get("/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(
    rol: Rol | None = None,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    q = select(Usuario)
    if rol:
        q = q.where(Usuario.rol == rol)
    return db.scalars(q.order_by(Usuario.created_at.desc())).all()


@router.post("/usuarios", response_model=UsuarioOut, status_code=201)
def crear_usuario(
    data: UsuarioAdminCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    if db.scalar(select(Usuario).where(Usuario.email == data.email)):
        raise HTTPException(400, "Email ya registrado")
    if db.scalar(select(Usuario).where(Usuario.rut == data.rut)):
        raise HTTPException(400, "RUT ya registrado")

    if data.rol == Rol.ENCARGADO and not data.sede_id:
        raise HTTPException(400, "Encargado debe tener sede_id asignada")

    user = Usuario(
        rut=data.rut,
        email=data.email,
        nombre=data.nombre,
        password_hash=hash_password(data.password),
        rol=data.rol,
        sede_id=data.sede_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/usuarios/{user_id}", response_model=UsuarioOut)
def actualizar_usuario(
    user_id: int,
    data: UsuarioUpdate,
    db: Session = Depends(get_db),
    admin: Usuario = Depends(require_admin),
):
    user = db.get(Usuario, user_id)
    if not user:
        raise HTTPException(404)
    if user.id == admin.id and data.baneado:
        raise HTTPException(400, "No puedes banearte a ti mismo")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/usuarios/{user_id}", status_code=204)
def eliminar_usuario(
    user_id: int,
    db: Session = Depends(get_db),
    admin: Usuario = Depends(require_admin),
):
    if user_id == admin.id:
        raise HTTPException(400, "No puedes eliminarte a ti mismo")
    user = db.get(Usuario, user_id)
    if not user:
        raise HTTPException(404)
    db.delete(user)
    db.commit()


@router.patch("/usuarios/{user_id}/banear")
def banear(
    user_id: int,
    db: Session = Depends(get_db),
    admin: Usuario = Depends(require_admin),
):
    if user_id == admin.id:
        raise HTTPException(400, "No puedes banearte a ti mismo")
    user = db.get(Usuario, user_id)
    if not user:
        raise HTTPException(404)
    user.baneado = True
    db.commit()
    return {"ok": True}


@router.patch("/usuarios/{user_id}/desbanear")
def desbanear(
    user_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    user = db.get(Usuario, user_id)
    if not user:
        raise HTTPException(404)
    user.baneado = False
    db.commit()
    return {"ok": True}


# ============ SEDES ============
@router.get("/sedes", response_model=list[SedeOut])
def listar_sedes(db: Session = Depends(get_db), _: Usuario = Depends(require_admin)):
    return db.scalars(select(Sede)).all()


@router.post("/sedes", response_model=SedeOut, status_code=201)
def crear_sede(
    data: SedeCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    s = Sede(**data.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


# ============ MESAS ============
@router.post("/mesas", response_model=MesaOut, status_code=201)
def crear_mesa(
    data: MesaCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    m = Mesa(**data.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("/mesas", response_model=list[MesaOut])
def listar_mesas(
    sede_id: int | None = None,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin),
):
    q = select(Mesa)
    if sede_id:
        q = q.where(Mesa.sede_id == sede_id)
    return db.scalars(q).all()
