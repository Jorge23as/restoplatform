from datetime import datetime
from enum import Enum
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Rol(str, Enum):
    CLIENTE = "cliente"
    ENCARGADO = "encargado"
    ADMIN = "admin"


class EstadoPedido(str, Enum):
    PENDIENTE = "pendiente"
    CONFIRMADO = "confirmado"
    EN_PREPARACION = "en_preparacion"
    LISTO = "listo"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"


class EstadoPago(str, Enum):
    PENDIENTE = "pendiente"
    PAGADO = "pagado"
    RECHAZADO = "rechazado"
    REEMBOLSADO = "reembolsado"


class Sede(Base):
    __tablename__ = "sedes"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    direccion: Mapped[str] = mapped_column(String(200))
    telefono: Mapped[str] = mapped_column(String(20))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="sede")
    productos: Mapped[list["Producto"]] = relationship(back_populates="sede")
    mesas: Mapped[list["Mesa"]] = relationship(back_populates="sede")


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    rut: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nombre: Mapped[str] = mapped_column(String(100))
    rol: Mapped[Rol] = mapped_column(SQLEnum(Rol), default=Rol.CLIENTE)
    sede_id: Mapped[int | None] = mapped_column(ForeignKey("sedes.id"), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    baneado: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    sede: Mapped["Sede | None"] = relationship(back_populates="usuarios")
    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="cliente")


class Producto(Base):
    __tablename__ = "productos"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    descripcion: Mapped[str] = mapped_column(String(500), default="")
    precio: Mapped[float] = mapped_column(Float)
    categoria: Mapped[str] = mapped_column(String(50))
    imagen: Mapped[str] = mapped_column(String(255), default="")
    sede_id: Mapped[int] = mapped_column(ForeignKey("sedes.id"))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    sede: Mapped["Sede"] = relationship(back_populates="productos")
    inventario: Mapped["Inventario | None"] = relationship(back_populates="producto", uselist=False, cascade="all, delete-orphan")


class Inventario(Base):
    __tablename__ = "inventarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), unique=True)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, default=5)

    producto: Mapped["Producto"] = relationship(back_populates="inventario")


class Mesa(Base):
    __tablename__ = "mesas"
    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[int] = mapped_column(Integer)
    sede_id: Mapped[int] = mapped_column(ForeignKey("sedes.id"))
    capacidad: Mapped[int] = mapped_column(Integer, default=4)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)

    sede: Mapped["Sede"] = relationship(back_populates="mesas")


class Reserva(Base):
    __tablename__ = "reservas"
    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    mesa_id: Mapped[int] = mapped_column(ForeignKey("mesas.id"))
    sede_id: Mapped[int] = mapped_column(ForeignKey("sedes.id"))
    fecha: Mapped[datetime] = mapped_column(DateTime)
    n_personas: Mapped[int] = mapped_column(Integer)
    estado: Mapped[str] = mapped_column(String(20), default="confirmada")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Pedido(Base):
    __tablename__ = "pedidos"
    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    reserva_id: Mapped[int | None] = mapped_column(ForeignKey("reservas.id"), nullable=True)
    sede_id: Mapped[int] = mapped_column(ForeignKey("sedes.id"))
    total: Mapped[float] = mapped_column(Float)
    estado: Mapped[EstadoPedido] = mapped_column(SQLEnum(EstadoPedido), default=EstadoPedido.PENDIENTE)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    cliente: Mapped["Usuario"] = relationship(back_populates="pedidos")
    items: Mapped[list["PedidoItem"]] = relationship(back_populates="pedido", cascade="all, delete-orphan")
    pago: Mapped["Pago | None"] = relationship(back_populates="pedido", uselist=False, cascade="all, delete-orphan")


class PedidoItem(Base):
    __tablename__ = "pedido_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    cantidad: Mapped[int] = mapped_column(Integer)
    precio_unitario: Mapped[float] = mapped_column(Float)

    pedido: Mapped["Pedido"] = relationship(back_populates="items")
    producto: Mapped["Producto"] = relationship()


class Pago(Base):
    __tablename__ = "pagos"
    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), unique=True)
    monto: Mapped[float] = mapped_column(Float)
    estado: Mapped[EstadoPago] = mapped_column(SQLEnum(EstadoPago), default=EstadoPago.PENDIENTE)
    transbank_token: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    transbank_buy_order: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pedido: Mapped["Pedido"] = relationship(back_populates="pago")
