from fastapi import APIRouter, Depends, Request, status, BackgroundTasks
from sqlalchemy.orm import Session

from backend.user import controller
from backend.user.dtos import LoginResponseSchema, UserLoginSchema, UserResponseSchema, UserSchema
from db_scripts.db_connect import get_db

user_routes = APIRouter()

@user_routes.post("/register", response_model=UserResponseSchema, status_code=status.HTTP_201_CREATED)
async def register_user(body: UserSchema, bg_task: BackgroundTasks, db: Session = Depends(get_db)):
    return await controller.register_user(body, bg_task, db)

@user_routes.post("/login", response_model=LoginResponseSchema, status_code=status.HTTP_200_OK)
def login_user(body: UserLoginSchema, db: Session = Depends(get_db)):
    return controller.login_user(body, db)

@user_routes.get("/auth", response_model=UserResponseSchema, status_code=status.HTTP_200_OK)
def is_auth(request: Request, db: Session = Depends(get_db)):
    return controller.is_auth(request, db)