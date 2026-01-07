from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field

class DocumentBase(SQLModel):
    title: str
    filename: str
    content_type: str
    file_size: int

class Document(DocumentBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    file_url: str
    owner_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    extracted_text: Optional[str] = None
    ocr_status: str = Field(default="pending") # pending, processing, completed, failed
    embedding_status: str = Field(default="pending") # pending, completed, failed

class DocumentCreate(DocumentBase):
    pass

class DocumentRead(DocumentBase):
    id: int
    file_url: str
    created_at: datetime
    owner_id: int
    extracted_text: Optional[str] = None
    ocr_status: str = "pending"
    embedding_status: str = "pending"
