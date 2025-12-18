from fastapi import APIRouter, Depends, HTTPException
from starlette import status
from typing import List
from dependencies import db_dependency
import models
from schemas import AddToCartRequest, CartItemResponse


router = APIRouter(
    prefix='/cart',
    tags=['cart']
)


@router.post('/add', status_code=201)
async def add_to_cart(
    request: AddToCartRequest,
    db: db_dependency
):
    user_id = request.user_id
    dish_id = request.dish_id
    quantity_to_add = request.quantity
    
    user = db.query(models.Users).filter(models.Users.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    dish = db.query(models.Dish).filter(models.Dish.id == dish_id).first()
    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")

    existing_cart_item = db.query(models.CartItem).filter(
        models.CartItem.user_id == user_id,
        models.CartItem.dish_id == dish_id
    ).first()

    if existing_cart_item is not None:
        existing_cart_item.quantity = existing_cart_item.quantity + quantity_to_add
        cart_item = existing_cart_item
    else:
        cart_item = models.CartItem(
            user_id=user_id,
            dish_id=dish_id,
            quantity=quantity_to_add
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)
    return {"cart_item_id": cart_item.id, "quantity": cart_item.quantity}


@router.get('/{user_id}', response_model=List[CartItemResponse], status_code=200)
async def get_cart(user_id: int, db: db_dependency):
    user = db.query(models.Users).filter(models.Users.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    cart_items = db.query(models.CartItem).filter(models.CartItem.user_id == user_id).all()
    result = []
    
    for item in cart_items:
        cart_response = CartItemResponse(
            cart_item_id=item.id,
            dish_id=item.dish.id,
            dish_name=item.dish.name,
            dish_price=item.dish.price,
            quantity=item.quantity
        )
        result.append(cart_response)
    
    return result


@router.delete('/{user_id}/clear', status_code=204)
async def clear_cart(user_id: int, db: db_dependency):
    user = db.query(models.Users).filter(models.Users.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    cart_items_query = db.query(models.CartItem).filter(models.CartItem.user_id == user_id)
    cart_items_query.delete()
    db.commit()
    return None


@router.post('/{user_id}/checkout', status_code=201)
async def checkout_cart(user_id: int, db: db_dependency):
    user = db.query(models.Users).filter(models.Users.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    cart_items = db.query(models.CartItem).filter(models.CartItem.user_id == user_id).all()
    if cart_items is None or len(cart_items) == 0:
        raise HTTPException(status_code=400, detail="Cart is empty")
    
    total = 0.0
    for item in cart_items:
        item_total = item.quantity * item.dish.price
        total = total + item_total
    
    new_order = models.Order(user_id=user_id, total=total)
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    order_id = new_order.id
    for item in cart_items:
        order_item = models.OrderItem(
            order_id=order_id,
            dish_id=item.dish_id,
            quantity=item.quantity,
            price=item.dish.price
        )
        db.add(order_item)
    
    cart_items_to_delete = db.query(models.CartItem).filter(models.CartItem.user_id == user_id)
    cart_items_to_delete.delete()
    db.commit()
    
    return {'order_id': new_order.id, 'total': float(total)}

