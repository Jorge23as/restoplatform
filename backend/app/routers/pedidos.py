from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select
from app.core.database import get_db
from app.deps import require_cliente, require_encargado
from app.models import Pedido, PedidoItem, Producto, EstadoPedido, Usuario, Rol
from app.schemas import PedidoCreate, PedidoOut

router = APIRouter(prefix="/pedidos", tags=["pedidos"])


@router.post("", response_model=PedidoOut, status_code=201)
def crear_pedido(
    data: PedidoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    if not data.items:
        raise HTTPException(400, "El pedido debe tener al menos un ítem")

    # Validar stock y calcular total en una sola transacción
    total = 0.0
    items_data: list[tuple[Producto, int]] = []

    for item in data.items:
        # SELECT FOR UPDATE para evitar race conditions
        producto = db.execute(
            select(Producto)
            .options(joinedload(Producto.inventario))
            .where(Producto.id == item.producto_id)
            .with_for_update(of=Producto)
        ).scalar_one_or_none()

        if not producto or not producto.activo:
            raise HTTPException(400, f"Producto {item.producto_id} no disponible")
        if not producto.inventario:
            raise HTTPException(400, f"Producto {producto.nombre} sin inventario")
        if producto.inventario.stock < item.cantidad:
            raise HTTPException(
                400,
                f"Stock insuficiente para {producto.nombre} (disponible: {producto.inventario.stock})"
            )

        items_data.append((producto, item.cantidad))
        total += producto.precio * item.cantidad

    pedido = Pedido(
        cliente_id=user.id,
        sede_id=data.sede_id,
        reserva_id=data.reserva_id,
        total=total,
        estado=EstadoPedido.PENDIENTE,
    )
    db.add(pedido)
    db.flush()

    for producto, cantidad in items_data:
        db.add(PedidoItem(
            pedido_id=pedido.id,
            producto_id=producto.id,
            cantidad=cantidad,
            precio_unitario=producto.precio,
        ))
        producto.inventario.stock -= cantidad

    db.commit()
    db.refresh(pedido)
    return pedido


@router.get("/mis", response_model=list[PedidoOut])
def mis_pedidos(
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    return db.scalars(
        select(Pedido)
        .where(Pedido.cliente_id == user.id)
        .order_by(Pedido.created_at.desc())
    ).all()


@router.get("/sede", response_model=list[PedidoOut])
def pedidos_sede(
    estado: EstadoPedido | None = None,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    """Encargado ve pedidos de su sede. Admin ve todos."""
    q = select(Pedido).order_by(Pedido.created_at.desc())
    if user.rol == Rol.ENCARGADO:
        q = q.where(Pedido.sede_id == user.sede_id)
    if estado:
        q = q.where(Pedido.estado == estado)
    return db.scalars(q).all()


@router.get("/{pedido_id}", response_model=PedidoOut)
def obtener(
    pedido_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    p = db.get(Pedido, pedido_id)
    if not p:
        raise HTTPException(404)
    if user.rol == Rol.CLIENTE and p.cliente_id != user.id:
        raise HTTPException(403, "No puedes ver pedidos de otros clientes")
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403, "Pedido no es de tu sede")
    return p


@router.patch("/{pedido_id}/confirmar")
def confirmar(
    pedido_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    p = db.get(Pedido, pedido_id)
    if not p:
        raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403)
    if p.estado in (EstadoPedido.CANCELADO, EstadoPedido.ENTREGADO):
        raise HTTPException(400, f"Pedido en estado {p.estado.value} no se puede confirmar")
    p.estado = EstadoPedido.CONFIRMADO
    db.commit()
    return {"ok": True, "estado": p.estado.value}


@router.patch("/{pedido_id}/preparar")
def preparar(pedido_id: int, db: Session = Depends(get_db), user: Usuario = Depends(require_encargado)):
    p = db.get(Pedido, pedido_id)
    if not p: raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403)
    p.estado = EstadoPedido.EN_PREPARACION
    db.commit()
    return {"ok": True}


@router.patch("/{pedido_id}/listo")
def listo(pedido_id: int, db: Session = Depends(get_db), user: Usuario = Depends(require_encargado)):
    p = db.get(Pedido, pedido_id)
    if not p: raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403)
    p.estado = EstadoPedido.LISTO
    db.commit()
    return {"ok": True}


@router.patch("/{pedido_id}/entregar")
def entregar(pedido_id: int, db: Session = Depends(get_db), user: Usuario = Depends(require_encargado)):
    p = db.get(Pedido, pedido_id)
    if not p: raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403)
    p.estado = EstadoPedido.ENTREGADO
    db.commit()
    return {"ok": True}


@router.patch("/{pedido_id}/cancelar")
def cancelar(
    pedido_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    p = db.get(Pedido, pedido_id)
    if not p: raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and p.sede_id != user.sede_id:
        raise HTTPException(403)
    if p.estado == EstadoPedido.CANCELADO:
        raise HTTPException(400, "Ya está cancelado")

    # Devolver stock
    for item in p.items:
        if item.producto and item.producto.inventario:
            item.producto.inventario.stock += item.cantidad

    p.estado = EstadoPedido.CANCELADO
    db.commit()
    return {"ok": True}
