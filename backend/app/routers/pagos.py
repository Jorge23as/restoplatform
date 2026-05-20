from fastapi import APIRouter, Depends, HTTPException, Form
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
from transbank.webpay.webpay_plus.transaction import Transaction
from transbank.common.options import WebpayOptions
from transbank.common.integration_type import IntegrationType
from app.core.database import get_db
from app.core.config import settings
from app.deps import require_cliente
from app.models import Pedido, Pago, EstadoPago, EstadoPedido, Usuario
from app.schemas import PagoInit

router = APIRouter(prefix="/pagos", tags=["pagos"])


def get_tx():
    return Transaction(WebpayOptions(
        commerce_code=settings.transbank_commerce_code,
        api_key=settings.transbank_api_key,
        integration_type=IntegrationType.TEST,
    ))


@router.post("/iniciar/{pedido_id}", response_model=PagoInit)
def iniciar_pago(
    pedido_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    pedido = db.get(Pedido, pedido_id)
    if not pedido or pedido.cliente_id != user.id:
        raise HTTPException(404, "Pedido no encontrado")
    if pedido.pago and pedido.pago.estado == EstadoPago.PAGADO:
        raise HTTPException(400, "Pedido ya pagado")

    buy_order = f"OC-{pedido.id}-{int(pedido.created_at.timestamp())}"
    session_id = f"S-{user.id}"
    return_url = f"{settings.frontend_url}/pago/retorno"

    response = get_tx().create(buy_order, session_id, int(pedido.total), return_url)

    # Crear o actualizar pago
    if pedido.pago:
        pedido.pago.transbank_token = response["token"]
        pedido.pago.transbank_buy_order = buy_order
        pedido.pago.estado = EstadoPago.PENDIENTE
    else:
        pago = Pago(
            pedido_id=pedido.id,
            monto=pedido.total,
            transbank_token=response["token"],
            transbank_buy_order=buy_order,
        )
        db.add(pago)

    db.commit()
    return PagoInit(url=response["url"], token=response["token"])


@router.post("/confirmar")
def confirmar_pago(token_ws: str = Form(...), db: Session = Depends(get_db)):
    """Webpay redirige acá con token_ws como POST"""
    response = get_tx().commit(token_ws)
    pago = db.scalar(select(Pago).where(Pago.transbank_token == token_ws))
    if not pago:
        raise HTTPException(404, "Pago no encontrado")

    if response.get("status") == "AUTHORIZED" and response.get("response_code") == 0:
        pago.estado = EstadoPago.PAGADO
        if pago.pedido:
            pago.pedido.estado = EstadoPedido.CONFIRMADO
    else:
        pago.estado = EstadoPago.RECHAZADO

    db.commit()

    # Redirigir al frontend con resultado
    estado = "exitoso" if pago.estado == EstadoPago.PAGADO else "rechazado"
    return RedirectResponse(
        url=f"{settings.frontend_url}/pago/resultado?estado={estado}&pedido={pago.pedido_id}",
        status_code=303,
    )


@router.get("/estado/{pedido_id}")
def estado_pago(
    pedido_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_cliente),
):
    pedido = db.get(Pedido, pedido_id)
    if not pedido or pedido.cliente_id != user.id:
        raise HTTPException(404)
    if not pedido.pago:
        return {"estado": "sin_pago"}
    return {
        "estado": pedido.pago.estado.value,
        "monto": pedido.pago.monto,
        "pedido_estado": pedido.estado.value,
    }
