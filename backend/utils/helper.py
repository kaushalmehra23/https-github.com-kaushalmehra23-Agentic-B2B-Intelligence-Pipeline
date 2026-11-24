from uuid import UUID
from fastapi import Depends, HTTPException, Request, status
import jwt
from sqlalchemy.orm import Session
from backend.services.model import Message
from backend.user.model import UserModel
from backend.utils.schema import MessageSchema
from db_scripts.db_connect import get_db
from configs.db_config import settings
from logger import logging
from backend.services.model import Conversation


def is_auth(request: Request, db: Session = Depends(get_db)):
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
    
    except jwt.InvalidTokenError:
        raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired login again"
            )
        


async def save_msg(db: Session, message: MessageSchema) -> None:
    try:
        new_message = Message(
            conversation_id=UUID(message.thread_id),
            role=message.role,
            content=message.content,
            )
        db.add(new_message)
        
        if message.role == "user":
            conv = db.query(Conversation).filter(Conversation.id == UUID(message.thread_id)).first()
            if conv and not conv.title:
                conv.title = message.content
                
        db.commit()
        
    except Exception as e:
        logging.error(f"Error while saving message: {e}")
        raise