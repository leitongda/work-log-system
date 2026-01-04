"""
Task model - executable work units with status and deadlines.
"""
import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, ForeignKey, DateTime, Date, Text, Integer, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import enum

from app.core.database import Base


class TaskPriority(str, enum.Enum):
    """Task priority levels."""
    P0 = "p0"  # 紧急
    P1 = "p1"  # 重要
    P2 = "p2"  # 普通


class TaskStatus(str, enum.Enum):
    """Task status values."""
    TODO = "todo"
    DOING = "doing"
    REVIEW = "review"
    DONE = "done"
    HOLD = "hold"


class Task(Base):
    """
    Task model - executable unit with status, deadline, and definition of done.
    
    任务标题使用动词开头：整理/撰写/对齐/推进/复盘
    """
    __tablename__ = "tasks"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Task title (动词开头)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # Description
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Project relationship
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True)
    
    # Assignee and Creator
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    creator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Priority (P0/P1/P2)
    priority: Mapped[TaskPriority] = mapped_column(
        SQLEnum(TaskPriority, name="task_priority"),
        default=TaskPriority.P2,
        nullable=False
    )
    
    # Status (Todo/Doing/Review/Done/Hold)
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus, name="task_status"),
        default=TaskStatus.TODO,
        nullable=False,
        index=True
    )
    
    # Due date
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    # Definition of Done (验收标准)
    definition_of_done: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Dependencies and risks
    dependencies: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Output links (关联产出链接)
    output_links: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String(500)), nullable=True)
    
    # Progress percentage (0-100)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    
    # Estimated hours
    estimated_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="tasks")
    assignee: Mapped[Optional["User"]] = relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id])
    creator: Mapped["User"] = relationship("User", back_populates="created_tasks", foreign_keys=[creator_id])
    daily_logs: Mapped[List["DailyLog"]] = relationship("DailyLog", back_populates="task")


# Import for type hints
from app.models.user import User
from app.models.project import Project
from app.models.daily_log import DailyLog

