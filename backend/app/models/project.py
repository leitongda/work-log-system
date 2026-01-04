"""
Project model - complete work items with milestones and deliverables.
"""
import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, ForeignKey, DateTime, Date, Text, Integer, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.core.database import Base


class ProjectStatus(str, enum.Enum):
    """Project status values."""
    PLANNING = "planning"
    ACTIVE = "active"
    COMPLETED = "completed"
    HOLD = "hold"
    CANCELLED = "cancelled"


class Project(Base):
    """
    Project model - complete work items with milestones and deliverables.
    
    项目结束后 7 天内需补齐"结果+复盘"，状态改为 Completed
    """
    __tablename__ = "projects"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Basic info
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    
    # Background and goal
    background: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    goal: Mapped[str] = mapped_column(Text, nullable=False)  # 目标（可量化）
    
    # Organization
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    
    # Owner
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Status
    status: Mapped[ProjectStatus] = mapped_column(
        SQLEnum(ProjectStatus, name="project_status"),
        default=ProjectStatus.PLANNING,
        nullable=False,
        index=True
    )
    
    # Progress (0-100)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    
    # Dates
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    # Milestones (关键里程碑) - stored as JSON
    # Format: [{"name": "...", "date": "...", "status": "..."}]
    milestones: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Deliverables (交付物清单) - stored as JSON
    # Format: [{"name": "...", "link": "...", "status": "..."}]
    deliverables: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Risks and countermeasures (风险与对策)
    risks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Retrospective (结果+复盘)
    retrospective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project")
    daily_logs: Mapped[List["DailyLog"]] = relationship("DailyLog", back_populates="project")
    knowledge_items: Mapped[List["Knowledge"]] = relationship("Knowledge", back_populates="project")


# Import for type hints
from app.models.task import Task
from app.models.daily_log import DailyLog
from app.models.knowledge import Knowledge

