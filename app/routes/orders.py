from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_current_user
from app.schemas import OrderResponse
from database.connection import get_db
from database.models import OrderModel


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_details(
    order_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.get(OrderModel, order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if current_user["role"] == "customer":
        if order.customer_id != current_user["user_id"]:
            raise HTTPException(
                status_code=404,
                detail="Order not found",
            )

    elif current_user["role"] not in {"agent", "admin"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this resource",
        )

    return OrderResponse(
        order_number=order.order_number,
        customer_id=order.customer_id,
        product_name=order.product_name,
        quantity=order.quantity,
        total_amount=order.total_amount,
        order_status=order.order_status,
    )
