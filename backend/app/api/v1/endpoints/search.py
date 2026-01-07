from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select
from app.api import deps
from app.models.document import Document
from app.core.vector_db import vector_db
from app.core.embedding import get_embedding

router = APIRouter()

@router.get("/", response_model=List[dict])
def search_documents(
    q: str = Query(...),
    limit: int = 10,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user),
):
    results = []

    # 1. Vector Search (Semantic)
    try:
        query_vector = get_embedding(q)
        vector_results = vector_db.client.search(
            collection_name=vector_db.collection_name,
            query_vector=query_vector,
            limit=limit
        )
        
        # Collect IDs from vector search
        # vector_results is a list of ScoredPoint
        # payload has 'doc_id', 'text', 'chunk_index'
        
        for point in vector_results:
            results.append({
                "type": "semantic",
                "score": point.score,
                "text": point.payload.get("text", ""),
                "doc_id": point.payload.get("doc_id"),
                "chunk_index": point.payload.get("chunk_index")
            })
            
    except Exception as e:
        print(f"Vector search failed: {e}")

    # 2. Keyword Search (DB)
    # Simple ILIKE on title or extracted_text
    # Note: extracted_text might be large, so maybe just title for now or limited text
    statement = select(Document).where(Document.owner_id == current_user.id).where(Document.title.ilike(f"%{q}%"))
    db_docs = db.exec(statement).all()
    
    for doc in db_docs:
        # Check if this doc is already in results (avoid duplicates if possible, or just append)
        # For simplicity, we just append as a 'document' match
        results.append({
            "type": "keyword",
            "score": 1, 
            "text": f"Document Title Match: {doc.title}",
            "doc_id": doc.id,
            "filename": doc.filename
        })

    # Sort combined results by score (desc)
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return results
