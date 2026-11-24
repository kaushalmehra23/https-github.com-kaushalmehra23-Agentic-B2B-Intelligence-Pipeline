from typing import Literal

from pydantic import BaseModel

class MessageSchema(BaseModel):
    thread_id: str
    role: Literal["user", "assistant"]
    content: str