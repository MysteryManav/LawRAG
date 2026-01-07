"""
Chat API Endpoint
Uses the LangGraph RAG pipeline for document-based Q&A
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from pydantic import BaseModel
from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.chat import (
    ChatSession,
    ChatMessage,
    ChatSessionCreate,
    ChatSessionRead,
    ChatMessageRead,
)
from app.core.rag_graph import run_rag
from app.core.llm_providers import get_available_models, check_model_availability
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


# ==================== Models ====================
class ChatRequest(BaseModel):
    message: str
    model: str  # Required: e.g., "gemini:gemini-2.5-flash"
    session_id: Optional[int] = None
    doc_ids: Optional[List[int]] = None  # For doc-specific context


class ChatResponse(BaseModel):
    reply: str
    sources: List[str]
    session_id: int
    confidence: float = 0.0  # 0-100 confidence score
    hallucination_warning: Optional[str] = None
    error: Optional[str] = None


class ModelsResponse(BaseModel):
    models: List[dict]


# ==================== Endpoints ====================


@router.get("/models", response_model=ModelsResponse)
def list_available_models():
    """Get list of available LLM models with availability status."""
    return {"models": get_available_models()}


@router.post("/", response_model=ChatResponse)
def chat_with_docs(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    # Parse model string "provider:model_name"
    if ":" not in request.model:
        raise HTTPException(
            status_code=400, detail="Invalid model format. Use 'provider:model_name'"
        )

    provider, model_name = request.model.split(":", 1)

    # Check model availability
    available, message = check_model_availability(provider)
    if not available:
        raise HTTPException(status_code=400, detail=message)

    # Get or create session
    session = None
    if request.session_id:
        session = db.get(ChatSession, request.session_id)
        if not session or session.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        # Create new session
        doc_ids_str = ",".join(map(str, request.doc_ids or []))
        session = ChatSession(
            title=request.message[:50] + "..."
            if len(request.message) > 50
            else request.message,
            user_id=current_user.id,
            doc_ids=doc_ids_str,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=request.message,
        model_used=request.model,
    )
    db.add(user_msg)
    db.commit()

    # Run RAG pipeline
    try:
        result = run_rag(
            question=request.message,
            provider=provider,
            model=model_name,
            doc_ids=request.doc_ids,
        )

        reply = result.get("answer", "")
        sources = result.get("sources", [])
        confidence = result.get("confidence", 0)
        hallucination_warning = result.get("hallucination_warning")

    except ValueError as e:
        # API key missing
        return ChatResponse(reply="", sources=[], session_id=session.id, error=str(e))
    except Exception as e:
        error_msg = str(e)
        if "rate" in error_msg.lower() or "limit" in error_msg.lower():
            error_msg = "Rate limit reached. Please wait a moment and try again."
        logger.error(f"RAG Error: {e}")
        return ChatResponse(
            reply="", sources=[], session_id=session.id, error=error_msg
        )

    # Save assistant message
    assistant_msg = ChatMessage(
        session_id=session.id, role="assistant", content=reply, model_used=request.model
    )
    db.add(assistant_msg)
    db.commit()

    return ChatResponse(
        reply=reply,
        sources=sources,
        session_id=session.id,
        confidence=round(confidence, 1),
        hallucination_warning=hallucination_warning,
    )


# ==================== Session Endpoints ====================


@router.get("/sessions", response_model=List[ChatSessionRead])
def list_sessions(
    db: Session = Depends(get_db), current_user: User = Depends(deps.get_current_user)
):
    """List all chat sessions for current user."""
    sessions = db.exec(
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
    ).all()
    return sessions


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageRead])
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """Get all messages for a session."""
    session = db.get(ChatSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = db.exec(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    ).all()
    return messages


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """Delete a chat session and its messages."""
    session = db.get(ChatSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    # Delete messages first
    messages = db.exec(
        select(ChatMessage).where(ChatMessage.session_id == session_id)
    ).all()
    for msg in messages:
        db.delete(msg)

    db.delete(session)
    db.commit()

    return {"message": "Session deleted"}
