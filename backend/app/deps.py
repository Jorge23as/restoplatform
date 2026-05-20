from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token
from app.models import Usuario, Rol

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token sin sub")
    user = db.get(Usuario, int(user_id))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario no encontrado")
    if user.baneado:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta baneada")
    if not user.activo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta inactiva")
    return user


def require_role(*roles: Rol):
    def checker(user: Usuario = Depends(get_current_user)) -> Usuario:
        if user.rol not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Permisos insuficientes. Requiere: {[r.value for r in roles]}"
            )
        return user
    return checker


require_admin = require_role(Rol.ADMIN)
require_encargado = require_role(Rol.ADMIN, Rol.ENCARGADO)
require_cliente = require_role(Rol.CLIENTE, Rol.ENCARGADO, Rol.ADMIN)
