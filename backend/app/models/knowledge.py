"""
Knowledge model - long-term value items including decisions, methods, and templates.
"""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, ForeignKey, DateTime, Text, Integer, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import enum

from app.core.database import Base


class KnowledgeCategory(str, enum.Enum):
    """Knowledge category types."""
    DECISION = "decision"      # 决策记录 - 为什么这样做？
    METHOD = "method"          # 最佳实践 - 怎么做效果好？
    SOLUTION = "solution"      # 问题方案 - 遇到问题怎么解决？
    TEMPLATE = "template"      # 文档模板 - 常用文档格式
    MATERIAL = "material"      # 复用材料 - 可直接使用的材料


class KnowledgeSourceType(str, enum.Enum):
    """Source type for knowledge items."""
    LOG = "log"
    PROJECT = "project"
    REPORT = "report"
    MANUAL = "manual"


class Knowledge(Base):
    """
    Knowledge model - for long-term value storage.
    
    决策必须能回溯到"为什么这么定"
    """
    __tablename__ = "knowledge"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Topic/Title
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    
    # Main content - Decision/Conclusion
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Rationale - Why this decision?
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Alternatives considered
    alternatives: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Impact scope
    impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Category
    category: Mapped[KnowledgeCategory] = mapped_column(
        SQLEnum(KnowledgeCategory, name="knowledge_category"),
        nullable=False,
        index=True
    )
    
    # Participants
    participants: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String(100)), nullable=True)
    
    # Tags for search
    tags: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String(50)), nullable=True)
    
    # Source information
    source_type: Mapped[Optional[KnowledgeSourceType]] = mapped_column(
        SQLEnum(KnowledgeSourceType, name="knowledge_source_type"),
        nullable=True
    )
    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    
    # Related project
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True)
    
    # Output links
    output_links: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String(500)), nullable=True)
    
    # Author
    author_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Visibility
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # View count for popularity
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="knowledge_items")


# Import for type hints
from app.models.project import Project

