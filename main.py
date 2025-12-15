from starlette import status
from fastapi import HTTPException

import models
from fastapi import FastAPI, Depends
from database import engine
from typing import Annotated
import auth
import restaurants
import cart
import profile
import admin
from auth import get_user
from dependencies import db_dependency

app = FastAPI()
# Router Pattern - модульна організація маршрутів по функціональності
app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(profile.router)
app.include_router(admin.router)

models.Base.metadata.create_all(bind=engine)

user_dependency = Annotated[dict, Depends(get_user)]


@app.get("/", status_code=status.HTTP_200_OK)
async def user(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail='Перевірка Swagger UI')
    return {"User": user}

