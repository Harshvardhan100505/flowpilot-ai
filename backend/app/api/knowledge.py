import os
from typing import List

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.database.session import get_db
from app.integrations.service import get_owner_openai_key
from app.knowledge.chunker import chunk_text, extract_text_from_bytes
from app.knowledge.embedder import generate_embeddings
from app.knowledge.vector_store import rebuild_owner_faiss_index, search_owner_knowledge
from app.models.entities import KnowledgeChunk, KnowledgeDocument, User
from app.schemas.knowledge import (
    KnowledgeDocumentResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


@router.post("/upload", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()
    filename = os.path.basename(file.filename or "document.txt")
    raw = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if not raw:
        raise AppError("Uploaded file is empty.", status_code=400, code="empty_file")
    if len(raw) > max_bytes:
        raise AppError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
            status_code=413,
            code="file_too_large",
        )

    text = extract_text_from_bytes(filename, raw)
    if not text:
        raise AppError("No readable text could be extracted from the uploaded file.", status_code=400)

    chunks = chunk_text(text, chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP)
    if not chunks:
        raise AppError("Document produced zero indexable chunks.", status_code=400)

    api_key = get_owner_openai_key(db, current_user.id)
    vectors, model_name = await generate_embeddings(chunks, api_key_override=api_key)

    doc = KnowledgeDocument(
        owner_id=current_user.id,
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(raw),
        chunk_count=len(chunks),
        embedding_model=model_name,
        status="indexed",
    )
    db.add(doc)
    db.flush()

    for idx, (content, vec) in enumerate(zip(chunks, vectors)):
        db.add(
            KnowledgeChunk(
                owner_id=current_user.id,
                document_id=doc.id,
                chunk_index=idx,
                content=content,
                token_estimate=max(len(content.split()), 1),
                metadata_json={"source": filename, "chunk_index": idx},
                embedding_json=vec,
            )
        )
    db.commit()
    db.refresh(doc)
    rebuild_owner_faiss_index(db, current_user.id)
    record_audit_event(
        db,
        "knowledge.upload",
        "knowledge_document",
        current_user.id,
        doc.id,
        {"filename": filename, "chunks": len(chunks), "embedding_model": model_name},
    )
    return KnowledgeDocumentResponse.model_validate(doc)


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    api_key = get_owner_openai_key(db, current_user.id)
    vectors, model_name = await generate_embeddings([payload.query], api_key_override=api_key)
    hits, backend = search_owner_knowledge(
        db=db,
        owner_id=current_user.id,
        query_vector=vectors[0],
        query_model=model_name,
        top_k=payload.top_k,
    )
    return KnowledgeSearchResponse(
        query=payload.query,
        top_k=payload.top_k,
        vector_backend=backend,
        embedding_model=model_name,
        results=hits,
    )


@router.get("/documents", response_model=List[KnowledgeDocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    docs = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.owner_id == current_user.id)
        .order_by(KnowledgeDocument.created_at.desc())
        .all()
    )
    return [KnowledgeDocumentResponse.model_validate(d) for d in docs]


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.id == document_id, KnowledgeDocument.owner_id == current_user.id)
        .first()
    )
    if not doc:
        raise NotFoundError("Knowledge document not found.")
    db.delete(doc)
    db.commit()
    rebuild_owner_faiss_index(db, current_user.id)
    record_audit_event(db, "knowledge.delete", "knowledge_document", current_user.id, document_id)
