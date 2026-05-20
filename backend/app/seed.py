"""Script de seed: crea usuarios, sedes, mesas y productos iniciales.

Uso:
    python -m app.seed
"""
from sqlalchemy import select
from app.core.database import SessionLocal, engine, Base
from app.core.security import hash_password
from app.models import Usuario, Sede, Mesa, Producto, Inventario, Rol


def seed():
    # Crear tablas si no existen (en desarrollo). En prod usar Alembic.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # ===== SEDES =====
        if not db.scalar(select(Sede)):
            print("Creando sedes...")
            sede1 = Sede(nombre="La Leña Temuco", direccion="Av. Alemania 456, Temuco", telefono="+56912345678")
            db.add(sede1)
            db.commit()
            db.refresh(sede1)
        else:
            sede1 = db.scalar(select(Sede))

        # ===== USUARIOS =====
        if not db.scalar(select(Usuario).where(Usuario.email == "admin@lalena.cl")):
            print("Creando usuarios...")
            admin = Usuario(
                rut="11111111-1",
                email="admin@lalena.cl",
                nombre="Admin Dueño",
                password_hash=hash_password("admin123"),
                rol=Rol.ADMIN,
            )
            encargado = Usuario(
                rut="22222222-2",
                email="encargado@lalena.cl",
                nombre="Carlos Encargado",
                password_hash=hash_password("encargado123"),
                rol=Rol.ENCARGADO,
                sede_id=sede1.id,
            )
            cliente = Usuario(
                rut="33333333-3",
                email="cliente@test.cl",
                nombre="Juan Cliente",
                password_hash=hash_password("cliente123"),
                rol=Rol.CLIENTE,
            )
            db.add_all([admin, encargado, cliente])
            db.commit()

        # ===== MESAS =====
        if not db.scalar(select(Mesa)):
            print("Creando mesas...")
            for i in range(1, 16):
                cap = 2 if i <= 5 else (4 if i <= 10 else 6)
                db.add(Mesa(numero=i, sede_id=sede1.id, capacidad=cap))
            db.commit()

        # ===== PRODUCTOS =====
        if not db.scalar(select(Producto)):
            print("Creando productos...")
            productos_data = [
                ("Lomo a lo Pobre", "Lomo vetado, huevos fritos, papas y cebolla", 8990, "Carne", "🥩", 20),
                ("Pollo Arvejado", "Trutro de pollo con arvejas y arroz", 6990, "Pollo", "🍗", 25),
                ("Cazuela de Vacuno", "Caldo con zapallo, choclo, papa y carne", 5990, "Carne", "🍲", 15),
                ("Ensalada César", "Lechuga, crutones, parmesano y aderezo", 4990, "Ensalada", "🥗", 30),
                ("Pastel de Choclo", "Pino, pollo, huevo duro y pasta de choclo", 7490, "Carne", "🫕", 18),
                ("Empanadas de Pino", "Masa horneada rellena de pino tradicional", 2490, "Entrada", "🥟", 50),
                ("Congrio Frito", "Congrio dorado con ensalada y papas mayo", 9990, "Pescado", "🐟", 12),
                ("Humitas", "Pasta de choclo envuelta en hojas", 3990, "Entrada", "🌽", 25),
            ]
            for nombre, desc, precio, cat, img, stock in productos_data:
                p = Producto(
                    nombre=nombre,
                    descripcion=desc,
                    precio=precio,
                    categoria=cat,
                    imagen=img,
                    sede_id=sede1.id,
                )
                db.add(p)
                db.flush()
                db.add(Inventario(producto_id=p.id, stock=stock, stock_minimo=5))
            db.commit()

        print("\n✓ Seed completado")
        print("\nUsuarios de prueba:")
        print("  Admin:     admin@lalena.cl / admin123")
        print("  Encargado: encargado@lalena.cl / encargado123")
        print("  Cliente:   cliente@test.cl / cliente123")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
