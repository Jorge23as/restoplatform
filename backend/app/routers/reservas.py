from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from app.core.database import get_db
from app.deps import require_cliente, require_encargado
from app.models import Reserva, Mesa, Usuario, Rol
from app.schemas import ReservaCreate, ReservaOut, MesaOut

router = APIRouter(prefix="/reservas", tags=["reservas"])


@router.get("/mesas/{sede_id}", response_model=list[MesaOut])
def listar_mesas(sede_id: int, db: Session = Depends(get_db)):
    """Listado público de mesas activas de una sede"""
    return db.scalars(
        select(Mesa).where(Mesa.sede_id == sede_id, Mesa.activa == True)
    ).all()


@router.get("/disponibilidad/{sede_id}")
def disponibilidad(
    sede_id: int,
    fecha: datetime,
    db: Session = Depends(get_db),
):
    """Devuelve qué mesas están ocupadas en un horario (±90 min)"""
    inicio = fecha - timedelta(minutes=90)
    fin = fecha + timedelta(minutes=90)

    ocupadas = db.scalars(
        select(Reserva.mesa_id).where(
            and_(
                Reserva.sede_id == sede_id,
                Reserva.estado == "confirmada",
                Reserva.fecha >= inicio,
                Reserva.fecha <= fin,
            )
        )
    ).all()
    return {"mesas_ocupadas": list(ocupadas)}


@router.post("", response_model=ReservaOut, status_code=201)
def crear_reserva(
    data: ReservaCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    mesa = db.get(Mesa, data.mesa_id)
    if not mesa or not mesa.activa:
        raise HTTPException(400, "Mesa no disponible")

    # Verificar que la mesa esté libre en ese horario
    inicio = data.fecha - timedelta(minutes=90)
    fin = data.fecha + timedelta(minutes=90)
    ocupada = db.scalar(
        select(Reserva).where(
            and_(
                Reserva.mesa_id == data.mesa_id,
                Reserva.estado == "confirmada",
                Reserva.fecha >= inicio,
                Reserva.fecha <= fin,
            )
        )
    )
    if ocupada:
        raise HTTPException(409, "Mesa ya reservada en ese horario")

    r = Reserva(
        cliente_id=user.id,
        mesa_id=data.mesa_id,
        sede_id=data.sede_id,
        fecha=data.fecha,
        n_personas=data.n_personas,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@router.get("/mis", response_model=list[ReservaOut])
def mis_reservas(db: Session = Depends(get_db), user: Usuario = Depends(require_cliente)):
    return db.scalars(
        select(Reserva)
        .where(Reserva.cliente_id == user.id)
        .order_by(Reserva.fecha.desc())
    ).all()


@router.patch("/{reserva_id}/cancelar")
def cancelar_reserva(
    reserva_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    r = db.get(Reserva, reserva_id)
    if not r:
        raise HTTPException(404)
    if user.rol == Rol.CLIENTE and r.cliente_id != user.id:
        raise HTTPException(403)
    r.estado = "cancelada"
    db.commit()
    return {"ok": True}
