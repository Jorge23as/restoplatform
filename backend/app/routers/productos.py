from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select
from app.core.database import get_db
from app.deps import require_encargado, require_admin
from app.models import Producto, Inventario, Usuario, Rol
from app.schemas import ProductoOut, ProductoCreate, ProductoUpdate, StockUpdate

router = APIRouter(prefix="/productos", tags=["productos"])


@router.get("", response_model=list[ProductoOut])
def listar(
    sede_id: int | None = None,
    categoria: str | None = None,
    db: Session = Depends(get_db),
):
    """Listado público de productos activos"""
    q = select(Producto).options(joinedload(Producto.inventario)).where(Producto.activo == True)
    if sede_id:
        q = q.where(Producto.sede_id == sede_id)
    if categoria and categoria != "Todos":
        q = q.where(Producto.categoria == categoria)
    return db.scalars(q).all()


@router.get("/{producto_id}", response_model=ProductoOut)
def obtener(producto_id: int, db: Session = Depends(get_db)):
    p = db.get(Producto, producto_id)
    if not p:
        raise HTTPException(404, "Producto no encontrado")
    return p


@router.post("", response_model=ProductoOut, status_code=201)
def crear(
    data: ProductoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    # Encargado solo puede crear en su sede
    if user.rol == Rol.ENCARGADO and user.sede_id != data.sede_id:
        raise HTTPException(403, "No puedes crear productos en otra sede")

    p = Producto(
        nombre=data.nombre,
        descripcion=data.descripcion,
        precio=data.precio,
        categoria=data.categoria,
        imagen=data.imagen,
        sede_id=data.sede_id,
    )
    db.add(p)
    db.flush()
    db.add(Inventario(producto_id=p.id, stock=data.stock_inicial))
    db.commit()
    db.refresh(p)
    return p


@router.patch("/{producto_id}", response_model=ProductoOut)
def actualizar(
    producto_id: int,
    data: ProductoUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    p = db.get(Producto, producto_id)
    if not p:
        raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and user.sede_id != p.sede_id:
        raise HTTPException(403, "Producto no es de tu sede")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(p, field, value)
    db.commit()
    db.refresh(p)
    return p


@router.patch("/{producto_id}/stock", response_model=ProductoOut)
def actualizar_stock(
    producto_id: int,
    data: StockUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_encargado),
):
    p = db.get(Producto, producto_id)
    if not p:
        raise HTTPException(404)
    if user.rol == Rol.ENCARGADO and user.sede_id != p.sede_id:
        raise HTTPException(403)

    if not p.inventario:
        p.inventario = Inventario(producto_id=p.id, stock=0)
    p.inventario.stock = data.stock
    if data.stock_minimo is not None:
        p.inventario.stock_minimo = data.stock_minimo
    db.commit()
    db.refresh(p)
    return p


@router.delete("/{producto_id}", status_code=204)
def eliminar(
    producto_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    """Solo admin puede borrar definitivamente. Encargados desactivan."""
    p = db.get(Producto, producto_id)
    if not p:
        raise HTTPException(404)
    db.delete(p)
    db.commit()
