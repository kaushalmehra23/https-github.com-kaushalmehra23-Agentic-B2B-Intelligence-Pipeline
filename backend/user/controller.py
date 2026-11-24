from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session
from backend.services.model import Conversation
from backend.user.dtos import UserLoginSchema, UserSchema
from backend.user.model import UserModel
from pwdlib import PasswordHash
import jwt
from jwt import InvalidTokenError
from backend.utils.mail import send_conf_email
from configs.db_config import settings
from datetime import datetime, timedelta

password_hash = PasswordHash.recommended()

def get_password_hash(password):
    return password_hash.hash(password)

def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)

async def register_user(body: UserSchema, bg_task: BackgroundTasks, db: Session):
    is_user = db.query(UserModel).filter(UserModel.username == body.username).first()
    if is_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username {body.username} already exists!"
        )
    
    is_email = db.query(UserModel).filter(UserModel.email == body.email).first()
    if is_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email {body.email} already exists!"
        )
        
    new_user = UserModel(
        name = body.name,
        username = body.username,
        hash_password = get_password_hash(body.password),
        email = body.email
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    ## Send confirmation mail
    # await send_email([body.email])
    bg_task.add_task(send_conf_email, [new_user.email])
    
    return new_user


def login_user(body: UserLoginSchema, db: Session):
    user = db.query(UserModel).filter(UserModel.username == body.username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wrong credentials"
        )
        
    if not verify_password(body.password, user.hash_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wrong credentials"
        )
    
    exp_time = datetime.now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    token  = jwt.encode(payload={"_id": user.id, "exp": exp_time.timestamp()}, key=settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    
    # Coversation history
    
    conv_history = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(10)
        .all()
    )
    
    return {
        "token": token,
        "user": user,
        "conv_history": conv_history
        }

def is_auth(request: Request, db: Session):
    try:
        jwt_token = request.headers.get("Authorization")
    
        if not jwt_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="You are unauthorized"
            )
            
        token = jwt_token.split(" ")[-1]
            
        data = jwt.decode(token, settings.SECRET_KEY, settings.ALGORITHM)
        user_id = data.get("_id")
        
        user = db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="You are unauthorized"
            )
            
        return user
    
    except InvalidTokenError:
        raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="You are unauthorized"
            )
    