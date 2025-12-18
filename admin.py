from fastapi import APIRouter, Depends, HTTPException
from starlette import status
from sqlalchemy.orm import Session
from dependencies import db_dependency, get_db
from auth import get_user
import models
from schemas import RestaurantAdminUpdate, RestaurantAdminResponse


router = APIRouter(
    prefix="/admin",
    tags=["admin"]
)


def _require_admin(user: dict = Depends(get_user), db: Session = Depends(get_db)):
    db_user = db.query(models.Users).filter(models.Users.id == user["id"]).first()
    if not db_user or not db_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return db_user


@router.get("/restaurants", response_model=list[RestaurantAdminResponse], status_code=status.HTTP_200_OK)
async def list_restaurants(db: db_dependency, admin: models.Users = Depends(_require_admin)):
    restaurants = db.query(models.Restaurant).all()
    return restaurants


@router.put("/restaurants/{restaurant_id}", response_model=RestaurantAdminResponse, status_code=status.HTTP_200_OK)
async def update_restaurant(
    restaurant_id: int,
    payload: RestaurantAdminUpdate,
    db: db_dependency,
    admin: models.Users = Depends(_require_admin)
):
    restaurant = db.query(models.Restaurant).filter(models.Restaurant.id == restaurant_id).first()
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")

    update_data = payload.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(restaurant, field, value)

    db.commit()
    db.refresh(restaurant)
    return restaurant


@router.delete("/restaurants/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_restaurant(
    restaurant_id: int,
    db: db_dependency,
    admin: models.Users = Depends(_require_admin)
):
    restaurant = db.query(models.Restaurant).filter(models.Restaurant.id == restaurant_id).first()
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")

    dishes = db.query(models.Dish).filter(models.Dish.restaurant_id == restaurant_id).all()
    for dish in dishes:
        db.delete(dish)

    db.delete(restaurant)
    db.commit()
    return None

