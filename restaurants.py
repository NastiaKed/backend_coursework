from fastapi import APIRouter, Depends, HTTPException, Query, Path
from starlette import status
from sqlalchemy.orm import Session
from typing import List, Optional
from dependencies import db_dependency
import models
from schemas import (
    RestaurantResponse,
    SaveFilterRequest,
    SaveFilterResponse,
    RestaurantDetailsResponse,
    DishResponse
)


router = APIRouter(
    prefix='/restaurants',
    tags=['restaurants']
)


@router.get("", response_model=List[RestaurantResponse], status_code=status.HTTP_200_OK)
async def get_all_restaurants(db: db_dependency):
    active_filter = models.Restaurant.is_active == 1
    restaurants = db.query(models.Restaurant).filter(active_filter).all()
    return restaurants


@router.get("/sort-all", response_model=List[RestaurantResponse], status_code=status.HTTP_200_OK)
async def get_sorted_restaurants(
    db: db_dependency,
    sort_by: str = Query(..., description="Сортування командами: distance_asc/desc, rating_asc/desc, delivery_fee_asc/desc")
):
    base_query = db.query(models.Restaurant).filter(models.Restaurant.is_active == 1)
    sorted_query = apply_sorting(base_query, sort_by)
    restaurants = sorted_query.all()
    return restaurants


@router.post("/filter", response_model=SaveFilterResponse, status_code=status.HTTP_201_CREATED)
async def save_filtered_restaurants(
    request: SaveFilterRequest,
    db: db_dependency
):
    has_categories = request.category_ids is not None and len(request.category_ids) > 0
    has_text_filters = request.text_filter_ids is not None and len(request.text_filter_ids) > 0
    
    if not has_categories and not has_text_filters:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Потрібно передати номер id category та/або text_filter")

    if has_categories:
        check_categories(db, request.category_ids)
    if has_text_filters:
        check_text_filters(db, request.text_filter_ids)

    query = db.query(models.Restaurant).filter(models.Restaurant.is_active == 1)

    if has_categories:
        query = query.join(models.Restaurant.categories)
        query = query.filter(models.Category.id.in_(request.category_ids))

    if has_text_filters:
        query = query.join(models.Restaurant.text_filters)
        query = query.filter(models.TextFilter.id.in_(request.text_filter_ids))

    query = query.distinct()
    restaurants = query.all()
    
    restaurant_ids = []
    for restaurant in restaurants:
        restaurant_ids.append(restaurant.id)

    saved = models.SavedSearch(
        category_ids=request.category_ids,
        text_filter_ids=request.text_filter_ids,
        restaurant_ids=restaurant_ids
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return SaveFilterResponse(search_id=saved.id)


@router.get("/sort-filtered", response_model=List[RestaurantResponse], status_code=status.HTTP_200_OK)
async def get_saved_restaurants(
    search_id: str,
    db: db_dependency,
    sort_by: Optional[str] = Query(None, description="Сортування командами: delivery_fee / distance / rating + increase or decrease")
):
    saved = db.query(models.SavedSearch).filter(models.SavedSearch.id == search_id).first()
    if saved is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved search не знайдено")

    if saved.restaurant_ids is None or len(saved.restaurant_ids) == 0:
        return []

    restaurant_ids_list = saved.restaurant_ids
    query = db.query(models.Restaurant).filter(models.Restaurant.id.in_(restaurant_ids_list))

    if sort_by:
        query = apply_sorting(query, sort_by)
        restaurants = query.all()
        return restaurants
    else:
        restaurants = query.all()
        restaurant_dict = {}
        for restaurant in restaurants:
            restaurant_dict[restaurant.id] = restaurant
        
        ordered_restaurants = []
        for restaurant_id in restaurant_ids_list:
            if restaurant_id in restaurant_dict:
                ordered_restaurants.append(restaurant_dict[restaurant_id])
        
        return ordered_restaurants


@router.get("/{restaurant_id}", response_model=RestaurantDetailsResponse)
async def get_restaurant_details(
        restaurant_id: int = Path(..., description="ID ресторану"),
        db: db_dependency = None
):
    restaurant = db.query(models.Restaurant).filter(models.Restaurant.id == restaurant_id).first()
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Such restaurant does not exist")

    dishes_query = db.query(models.Dish).filter(models.Dish.restaurant_id == restaurant_id)
    dishes_list = dishes_query.limit(6).all()
    
    dishes = []
    for dish in dishes_list:
        dishes.append(DishResponse.from_orm(dish))

    response = RestaurantDetailsResponse(
        id=restaurant.id,
        name=restaurant.name,
        description=restaurant.description,
        image_url=restaurant.image_url,
        rating=restaurant.rating,
        delivery_time=restaurant.delivery_time,
        dishes=dishes
    )
    return response


def apply_sorting(query, sort_by: Optional[str] = None):
    if sort_by is None or sort_by == "":
        return query

    sort_mapping = {
        "distance_increase": models.Restaurant.distance.asc(),
        "distance_decrease": models.Restaurant.distance.desc(),
        "rating_increase": models.Restaurant.rating.asc(),
        "rating_decrease": models.Restaurant.rating.desc(),
        "delivery_fee_increase": models.Restaurant.delivery_fee.asc(),
        "delivery_fee_decrease": models.Restaurant.delivery_fee.desc(),
    }

    sort_order = sort_mapping.get(sort_by)
    if sort_order is not None:
        return query.order_by(sort_order)

    return query


def check_categories(db: Session, category_ids: List[int]):
    categories = db.query(models.Category).filter(models.Category.id.in_(category_ids)).all()
    expected_count = len(category_ids)
    actual_count = len(categories)
    
    if actual_count != expected_count:
        found_ids = []
        for category in categories:
            found_ids.append(category.id)
        
        missing_ids = []
        for category_id in category_ids:
            if category_id not in found_ids:
                missing_ids.append(category_id)
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Не існує категорій з ID {missing_ids}"
        )
    return categories


def check_text_filters(db: Session, text_filter_ids: List[int]):
    text_filters = db.query(models.TextFilter).filter(models.TextFilter.id.in_(text_filter_ids)).all()
    expected_count = len(text_filter_ids)
    actual_count = len(text_filters)
    
    if actual_count != expected_count:
        found_ids = []
        for text_filter in text_filters:
            found_ids.append(text_filter.id)
        
        missing_ids = []
        for filter_id in text_filter_ids:
            if filter_id not in found_ids:
                missing_ids.append(filter_id)
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Нема текст. фільтрів з ID {missing_ids}"
        )
    return text_filters

