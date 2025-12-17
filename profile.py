from fastapi import APIRouter, Depends, HTTPException
from starlette import status
from dependencies import db_dependency
from auth import get_user
import models
from schemas import OrderResponse, OrderItemResponse


router = APIRouter(
    prefix='/profile',
    tags=['profile']
)


@router.get('/main')
async def get_profile(user: dict = Depends(get_user), db: db_dependency = None):
    db_user = db.query(models.Users).filter(models.Users.id == user['id']).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": db_user.id,
        "username": db_user.username
    }


@router.get('/orders', response_model=list[OrderResponse])
async def get_order_history(user: dict = Depends(get_user), db: db_dependency = None):
    user_id = user['id']
    orders = db.query(models.Order).filter(models.Order.user_id == user_id).order_by(models.Order.created_at.desc()).all()
    result = []
    for order in orders:
        items = [OrderItemResponse(
            dish_id=item.dish_id,
            dish_name=item.dish.name,
            quantity=item.quantity,
            price=item.price
        ) for item in order.items]
        result.append(OrderResponse(
            id=order.id,
            created_at=order.created_at,
            total=order.total,
            items=items
        ))
    return result

