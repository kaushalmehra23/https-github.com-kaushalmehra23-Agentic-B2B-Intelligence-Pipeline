from sqlalchemy.orm import Session
from backend.services import controller
from backend.user.model import UserModel
from backend.utils.helper import is_auth
from db_scripts.db_connect import get_db
from fastapi import APIRouter, Depends, HTTPException, Request, status
from backend.services.dtos import (CustomerProfileResponse,
                                           CustomerTicketsResponse,
                                           CustomerSummaryResponse,
                                           SemanticRetrieverResponse,
                                           FuzzyResponse)
from typing import List


router = APIRouter()

@router.get(
    "/customers/{customer_id}/profile",
    response_model=CustomerProfileResponse,
    status_code=status.HTTP_200_OK
)
def get_profile(customer_id: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return controller.get_profile(customer_id, db)


@router.get(
    "/customers/{customer_id}/tickets",
    response_model=CustomerTicketsResponse,
    status_code=status.HTTP_200_OK
)
def get_tickets(customer_id: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return controller.get_tickets(customer_id, db)

    
    
    
@router.get(
    "/customers/{customer_id}/summary",
    response_model=CustomerSummaryResponse,
    status_code=status.HTTP_200_OK
)
def get_summary(customer_id: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    return controller.get_summary(customer_id, db)
    
    

@router.get(
    "/retriever/{query}/semantic",
    response_model=List[SemanticRetrieverResponse],
    status_code=status.HTTP_200_OK
)
def semantic_retriever(request: Request, query: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    
    embedding_manager = request.app.state.embedding_manager
    try:
        response = controller.semantic_retriever(embedding_manager, query, db)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate embedding: {e}"
        )
    return response



@router.get(
    "/fuzzy_match/{query}",
    response_model=FuzzyResponse,
    status_code=status.HTTP_200_OK
)
def fuzzy_match(query: str, db: Session = Depends(get_db), user: UserModel = Depends(is_auth)):
    result = controller.fuzzy_match(query, db)
    if result:
        return result
    else:
        raise HTTPException(
            status_code=404,
            detail=f"No account named {query}"
            )
    
    
    