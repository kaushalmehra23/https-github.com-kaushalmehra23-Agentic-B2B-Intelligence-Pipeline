from typing import List

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from backend.services.dtos import ChatRequest, ConversationHistory, ResumeRequest
from backend.user.model import UserModel
from backend.utils.helper import is_auth
from backend.services import controller
from db_scripts.db_connect import get_db
router = APIRouter()


@router.post("/chat/stream", status_code=status.HTTP_200_OK)
async def stream_agent_response(req: Request, request: ChatRequest, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return await controller.stream_agent_response(db, req, request)

@router.post("/chat/new_chat", status_code=status.HTTP_200_OK)
async def new_chat(db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    thread_id  =  await controller.new_chat(db, user)
    return {"thread_id": str(thread_id)}

@router.get("/chat/conversation/{conv_id}", response_model=ConversationHistory, status_code=status.HTTP_200_OK)
async def conversations(conv_id: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return await controller.conversations(conv_id, db, user)

@router.post("/chat/resume", status_code=status.HTTP_200_OK)
async def resume_agent_response(req: Request, request: ResumeRequest, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return await controller.resume_agent_response(db, req, request)


    