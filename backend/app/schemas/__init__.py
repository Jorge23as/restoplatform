from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from app.models import Rol, EstadoPedido, EstadoPago


# ============ USUARIOS ============
class UsuarioBase(BaseModel):
    rut: str = Field(..., min_length=8, max_length=12)
    email: EmailStr
    nombre: str = Field(..., min_length=2, max_length=100)


class UsuarioCreate(UsuarioBase):
    password: str = Field(..., min_length=6, max_length=100)


class UsuarioAdminCreate(UsuarioCreate):
    rol: Rol = Rol.CLIENTE
    sede_id: int | None = None


class UsuarioUpdate(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None
    rol: Rol | None = None
    sede_id: int | None = None
    activo: bool | None = None
    baneado: bool | None = None


class UsuarioOut(UsuarioBase):
    id: int
    rol: Rol
    sede_id: int | None
    activo: bool
    baneado: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    rol: str
    user_id: int
    nombre: str


# ============ SEDES ============
class SedeBase(BaseModel):
    nombre: str
    direccion: str
    telefono: str


class SedeCreate(SedeBase):
    pass


class SedeOut(SedeBase):
    id: int
    activa: bool
    model_config = ConfigDict(from_attributes=True)


# ============ PRODUCTOS ============
class InventarioOut(BaseModel):
    stock: int
    stock_minimo: int
    model_config = ConfigDict(from_attributes=True)


class ProductoBase(BaseModel):
    nombre: str
    descripcion: str = ""
    precio: float = Field(..., gt=0)
    categoria: str
    imagen: str = ""
    sede_id: int


class ProductoCreate(ProductoBase):
    stock_inicial: int = 0


class ProductoUpdate(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    precio: float | None = None
    categoria: str | None = None
    imagen: str | None = None
    activo: bool | None = None


class ProductoOut(ProductoBase):
    id: int
    activo: bool
    inventario: InventarioOut | None = None
    model_config = ConfigDict(from_attributes=True)


class StockUpdate(BaseModel):
    stock: int = Field(..., ge=0)
    stock_minimo: int | None = None


# ============ MESAS ============
class MesaBase(BaseModel):
    numero: int
    sede_id: int
    capacidad: int = 4


class MesaCreate(MesaBase):
    pass


class MesaOut(MesaBase):
    id: int
    activa: bool
    model_config = ConfigDict(from_attributes=True)


# ============ RESERVAS ============
class ReservaCreate(BaseModel):
    mesa_id: int
    sede_id: int
    fecha: datetime
    n_personas: int = Field(..., ge=1, le=20)


class ReservaOut(BaseModel):
    id: int
    cliente_id: int
    mesa_id: int
    sede_id: int
    fecha: datetime
    n_personas: int
    estado: str
    model_config = ConfigDict(from_attributes=True)


# ============ PEDIDOS ============
class PedidoItemCreate(BaseModel):
    producto_id: int
    cantidad: int = Field(..., ge=1)


class PedidoCreate(BaseModel):
    sede_id: int
    reserva_id: int | None = None
    items: list[PedidoItemCreate]


class PedidoItemOut(BaseModel):
    id: int
    producto_id: int
    cantidad: int
    precio_unitario: float
    model_config = ConfigDict(from_attributes=True)


class PedidoOut(BaseModel):
    id: int
    cliente_id: int
    sede_id: int
    reserva_id: int | None
    total: float
    estado: EstadoPedido
    created_at: datetime
    items: list[PedidoItemOut]
    model_config = ConfigDict(from_attributes=True)


# ============ PAGOS ============
class PagoInit(BaseModel):
    url: str
    token: str


class PagoOut(BaseModel):
    id: int
    pedido_id: int
    monto: float
    estado: EstadoPago
    model_config = ConfigDict(from_attributes=True)
