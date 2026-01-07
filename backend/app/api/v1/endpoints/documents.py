from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlmodel import Session, select
from pydantic import BaseModel
from app.api import deps
from app.db.session import get_db, engine
from app.models.user import User
from app.models.document import Document, DocumentRead
from app.core.storage import storage
from app.core.parsers import parse_document
from app.core.embedding import get_embedding, get_embedding_batch
from app.core.sparse_embedding import get_sparse_embedding_batch
from app.core.vector_db import vector_db
from langchain_text_splitters import RecursiveCharacterTextSplitter
import uuid
import logging
from fastapi.responses import StreamingResponse

# Setup Logging
logger = logging.getLogger(__name__)

router = APIRouter()

# Recursive splitter respects sentence/paragraph boundaries
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    separators=["\n\n", "\n", ". ", ", ", " ", ""],
)


def chunk_text(text: str) -> List[str]:
    """Chunk text using recursive character splitter."""
    if not text:
        return []
    return text_splitter.split_text(text)


def update_doc_safe(doc_id: int, updates: dict):
    """Safe database update helper"""
    with Session(engine) as db:
        try:
            doc = db.get(Document, doc_id)
            if doc:
                for key, value in updates.items():
                    setattr(doc, key, value)
                db.add(doc)
                db.commit()
        except Exception as e:
            logger.error(f"DB Update Failed for {doc_id}: {e}")


def process_document(doc_id: int, file_content: bytes, filename: str):
    logger.info(f"START Processing Doc ID: {doc_id} Name: {filename}")

    try:
        # Step 1: Extraction
        update_doc_safe(doc_id, {"ocr_status": "processing"})
        text, is_scanned = parse_document(file_content, filename)

        if is_scanned:
            logger.warning(f"Doc {doc_id} is scanned/empty.")
            update_doc_safe(
                doc_id,
                {
                    "ocr_status": "failed",
                    "embedding_status": "failed",
                    "extracted_text": "[SCANNED DOCUMENT DETECTED - PLEASE UPLOAD TEXT PDF]",
                },
            )
            return

        if not text or len(text.strip()) == 0:
            logger.warning(f"No text extracted for {doc_id}")
            update_doc_safe(
                doc_id, {"ocr_status": "failed", "embedding_status": "failed"}
            )
            return

        logger.info(f"Document {doc_id}: Extracted {len(text)} chars.")
        update_doc_safe(doc_id, {"extracted_text": text, "ocr_status": "completed"})

        # Step 2: Chunking (Recursive Splitter)
        chunks = chunk_text(text)
        if not chunks:
            logger.warning(f"No chunks created for {doc_id}")
            update_doc_safe(doc_id, {"embedding_status": "completed"})
            return

        logger.info(f"Document {doc_id}: Created {len(chunks)} chunks.")

        # Step 3: Embedding (Dense + Sparse for Hybrid Search)
        try:
            # Batch embeddings for efficiency
            dense_embeddings = get_embedding_batch(chunks)
            sparse_embeddings = get_sparse_embedding_batch(chunks)

            vector_db.upsert_vectors(
                doc_id, chunks, dense_embeddings, sparse_embeddings
            )
            update_doc_safe(doc_id, {"embedding_status": "completed"})
            logger.info(
                f"Document {doc_id}: Successfully embedded {len(chunks)} chunks (hybrid)."
            )
        except Exception as e:
            logger.error(f"Embedding Failed for {doc_id}: {e}")
            update_doc_safe(doc_id, {"embedding_status": "failed"})
            raise e

    except Exception as e:
        logger.error(f"CRITICAL FAILURE for {doc_id}: {e}", exc_info=True)
        update_doc_safe(doc_id, {"ocr_status": "failed", "embedding_status": "failed"})


@router.post("/upload", response_model=DocumentRead)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    # Validate file type
    allowed_extensions = (".pdf", ".docx", ".txt")
    if not file.filename.lower().endswith(allowed_extensions):
        raise HTTPException(
            status_code=400, detail="Only PDF, DOCX, and TXT files are supported."
        )

    file_ext = file.filename.split(".")[-1].lower()
    unique_filename = f"{uuid.uuid4()}.{file_ext}"
    contents = await file.read()

    # Storage
    storage.upload_file(contents, unique_filename, file.content_type)
    file_url = f"http://localhost:9000/lawrag-docs/{unique_filename}"

    # Create Doc with "processing" status
    doc = Document(
        title=file.filename,
        filename=unique_filename,
        content_type=file.content_type,
        file_size=len(contents),
        file_url=file_url,
        owner_id=current_user.id,
        ocr_status="processing",
        embedding_status="pending",
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    # === SYNCHRONOUS PROCESSING ===
    try:
        print(f"[UPLOAD] Starting sync processing for doc {doc.id}")
        logger.info(f"Parsing PDF: {unique_filename}")
        text, is_scanned = parse_document(contents, unique_filename)
        print(
            f"[UPLOAD] Parse result - is_scanned: {is_scanned}, text_len: {len(text) if text else 0}"
        )

        if is_scanned or not text.strip():
            print(f"[UPLOAD] FAILED: Scanned or empty PDF")
            doc.ocr_status = "failed"
            doc.embedding_status = "failed"
            doc.extracted_text = "[SCANNED OR EMPTY PDF - NO TEXT EXTRACTED]"
            db.add(doc)
            db.commit()
            db.refresh(doc)
            return doc

        print(f"[UPLOAD] Text extraction successful, updating DB...")
        doc.extracted_text = text
        doc.ocr_status = "completed"
        db.add(doc)
        db.commit()

        # Chunking & Embedding
        print(f"[UPLOAD] Starting chunking...")
        chunks = chunk_text(text)
        print(f"[UPLOAD] Created {len(chunks)} chunks")

        if chunks:
            print(f"[UPLOAD] Starting embedding...")
            embeddings = [get_embedding(chunk) for chunk in chunks]
            print(f"[UPLOAD] Embeddings created, upserting to vector DB...")
            vector_db.upsert_vectors(doc.id, chunks, embeddings)
            doc.embedding_status = "completed"
            print(f"[UPLOAD] Vector DB upsert complete")
        else:
            doc.embedding_status = "completed"

        db.add(doc)
        db.commit()
        db.refresh(doc)
        print(f"[UPLOAD] Document {doc.id} processed successfully!")
        logger.info(f"Document {doc.id} processed successfully.")

    except Exception as e:
        print(f"[UPLOAD] EXCEPTION: {type(e).__name__}: {str(e)}")
        import traceback

        traceback.print_exc()
        logger.error(f"Processing failed for {doc.id}: {e}", exc_info=True)
        doc.ocr_status = "failed"
        doc.embedding_status = "failed"
        doc.extracted_text = f"[PROCESSING ERROR: {str(e)}]"
        db.add(doc)
        db.commit()
        db.refresh(doc)

    return doc


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    data = storage.get_object(doc.filename)
    if not data:
        raise HTTPException(status_code=404, detail="File not found in storage")

    return StreamingResponse(
        data,
        media_type=doc.content_type,
        headers={"Content-Disposition": f"attachment; filename={doc.title}"},
    )


class DocumentUpdate(BaseModel):
    title: str


@router.patch("/{doc_id}")
def update_document(
    doc_id: int,
    update_data: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    doc.title = update_data.title
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(doc)
    db.commit()
    return {"status": "success", "id": doc_id}


@router.get("/test_ocr")
def test_ocr():
    try:
        from app.core.ocr import extract_text

        content = b"Hello World"
        text, used = extract_text(content, "test.txt")
        return {"status": "ok", "text": text, "ocr_used": used}
    except Exception as e:
        import traceback

        return {"status": "error", "detail": str(e), "trace": traceback.format_exc()}


@router.get("/", response_model=List[DocumentRead])
def read_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    statement = (
        select(Document)
        .where(Document.owner_id == current_user.id)
        .offset(skip)
        .limit(limit)
    )
    docs = db.exec(statement).all()
    return docs
