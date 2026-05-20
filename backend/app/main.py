from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routers import auth, productos, pedidos, reservas, pagos, admin

app = FastAPI(
    title="RestoPlatform API",
    version="0.1.0",
    description="Backend para plataforma digital de restaurantes PYME",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:4321", "http://127.0.0.1:4321"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(productos.router)
app.include_router(pedidos.router)
app.include_router(reservas.router)
app.include_router(pagos.router)
app.include_router(admin.router)


@app.get("/", tags=["root"])
def root():
    return {
        "app": "RestoPlatform API",
        "version": "0.1.0",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["root"])
def health():
    return {"status": "ok"}
