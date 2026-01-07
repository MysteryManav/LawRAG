from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from pydantic import BaseModel

# ==================== Chat Session ====================
class ChatSessionBase(SQLModel):
    title: str = "New Chat"

class ChatSession(ChatSessionBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    doc_ids: str = ""  # Comma-separated doc IDs for multi-doc context
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ChatSessionCreate(BaseModel):
    title: str = "New Chat"
    doc_ids: List[int] = []

class ChatSessionRead(ChatSessionBase):
    id: int
    user_id: int
    doc_ids: str
    created_at: datetime
    updated_at: datetime

# ==================== Chat Message ====================
class ChatMessageBase(SQLModel):
    role: str  # "user" or "assistant"
    content: str

class ChatMessage(ChatMessageBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="chatsession.id")
    model_used: Optional[str] = None  # e.g., "gemini-2.5-flash"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ChatMessageCreate(BaseModel):
    role: str
    content: str
    model_used: Optional[str] = None

class ChatMessageRead(ChatMessageBase):
    id: int
    session_id: int
    model_used: Optional[str]
    created_at: datetime
