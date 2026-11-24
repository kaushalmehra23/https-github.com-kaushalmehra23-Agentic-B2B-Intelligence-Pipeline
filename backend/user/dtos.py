from typing import List

from pydantic import BaseModel
from backend.services.dtos import ConvResponseSchema

class UserSchema(BaseModel):
    name: str
    username: str
    password: str
    email: str

class UserResponseSchema(BaseModel):
    id: int
    name: str
    username: str
    email: str
    
class UserLoginSchema(BaseModel):
    username: str
    password: str

class LoginResponseSchema(BaseModel):
    token: str
    conv_history: List[ConvResponseSchema]
    user: UserResponseSchema