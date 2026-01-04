"""
Knowledge Pydantic schemas.
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.knowledge import KnowledgeCategory, KnowledgeSourceType


class KnowledgeBase(BaseModel):
    """Base knowledge schema."""
    topic: str = Field(..., min_length=1, max_length=300, description="决策主题")
    decision: str = Field(..., min_length=1, description="结论")
    rationale: Optional[str] = Field(None, description="原因")
    alternatives: Optional[str] = Field(None, description="备选方案")
    impact: Optional[str] = Field(None, description="影响范围")
    category: KnowledgeCategory
    tags: Optional[List[str]] = None


class KnowledgeCreate(KnowledgeBase):
    """Schema for creating a knowledge entry."""
    participants: Optional[List[str]] = None
    project_id: Optional[UUID] = None
    output_links: Optional[List[str]] = None
    source_type: Optional[KnowledgeSourceType] = None
    source_id: Optional[UUID] = None
    is_public: bool = False


class KnowledgeUpdate(BaseModel):
    """Schema for updating a knowledge entry."""
    topic: Optional[str] = Field(None, min_length=1, max_length=300)
    decision: Optional[str] = None
    rationale: Optional[str] = None
    alternatives: Optional[str] = None
    impact: Optional[str] = None
    category: Optional[KnowledgeCategory] = None
    tags: Optional[List[str]] = None
    participants: Optional[List[str]] = None
    output_links: Optional[List[str]] = None
    is_public: Optional[bool] = None


class KnowledgeResponse(KnowledgeBase):
    """Schema for knowledge response."""
    id: UUID
    author_id: UUID
    project_id: Optional[UUID] = None
    participants: Optional[List[str]] = None
    output_links: Optional[List[str]] = None
    source_type: Optional[KnowledgeSourceType] = None
    source_id: Optional[UUID] = None
    is_public: bool
    view_count: int
    created_at: datetime
    updated_at: datetime
    
    # Nested info
    author_name: Optional[str] = None
    project_name: Optional[str] = None

    class Config:
        from_attributes = True


class KnowledgeList(BaseModel):
    """Schema for paginated knowledge list."""
    items: List[KnowledgeResponse]
    total: int
    page: int
    page_size: int

