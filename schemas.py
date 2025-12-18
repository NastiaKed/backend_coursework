from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class CategoryResponse(BaseModel):
    id: int
    name: str
    image_url: str

    class Config:
        from_attributes = True


class TextFilterResponse(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class RestaurantResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    image_url: Optional[str]
    rating: float
    delivery_time: Optional[int]
    delivery_fee: float
    min_order: float
    distance: float

    class Config:
        from_attributes = True


class SortOptionResponse(BaseModel):
    id: str
    name: str
    field: str
    order: str

    class Config:
        from_attributes = True


class SaveFilterRequest(BaseModel):
    category_ids: Optional[List[int]] = None
    text_filter_ids: Optional[List[int]] = None


class SaveFilterResponse(BaseModel):
    search_id: str


class DishResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: float
    weight: Optional[float]
    image_url: Optional[str]

    class Config:
        from_attributes = True


class RestaurantDetailsResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    image_url: Optional[str]
    rating: float
    delivery_time: Optional[int]
    dishes: List[DishResponse]

    class Config:
        from_attributes = True


class CartItemResponse(BaseModel):
    cart_item_id: int
    dish_id: int
    dish_name: str
    dish_price: float
    quantity: int

    class Config:
        from_attributes = True


class OrderItemResponse(BaseModel):
    dish_id: int
    dish_name: str
    quantity: int
    price: float

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: int
    created_at: datetime
    total: float
    items: list[OrderItemResponse]

    class Config:
        from_attributes = True
