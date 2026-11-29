from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    agent: str
    sources: list[str] = []
    retrieval: dict = {}

class DocumentRequest(BaseModel):
    text: str = Field(min_length=20, max_length=30000)
    source: str = Field(default="manual-entry", max_length=200)
