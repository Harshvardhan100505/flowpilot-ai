from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    content_type: str
    file_size_bytes: int
    chunk_count: int
    embedding_model: str
    status: str
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class KnowledgeSearchResultItem(BaseModel):
    chunk_id: str
    document_id: str
    source_document: str
    chunk_index: int
    content: str
    similarity_score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeSearchResponse(BaseModel):
    query: str
    top_k: int
    vector_backend: str
    embedding_model: str
    results: List[KnowledgeSearchResultItem]
