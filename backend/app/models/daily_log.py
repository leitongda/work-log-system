"""
Daily Log model - the core record unit for daily work entries.
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import String, ForeignKey, DateTime, Date, Text, Numeric, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import enum

from app.core.database import Base


class LogStatus(str, enum.Enum):
    """Status of a daily log entry."""
    DONE = "done"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"


class DailyLog(Base):
    """
    Daily Log Entry - the smallest granularity of work records.
    
    Core fields following the principle:
    做了什么 → 产出是什么 → 下一步是什么 → 风险是什么
    """
    __tablename__ = "daily_logs"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Core fields
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    log_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    
    # What did you do? (必填)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Output/Link (产出/链接 - 文档/PR/会议纪要)
    output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Time spent (耗时，小时)
    time_spent: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2), nullable=True)
    
    # Status (Done / In Progress / Blocked)
    status: Mapped[LogStatus] = mapped_column(
        SQLEnum(LogStatus, name="log_status"),
        default=LogStatus.DONE,
        nullable=False
    )
    
    # Blocker (阻塞点 - 是什么、需要谁)
    blocker: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Next step (下一步)
    next_step: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Tags (标签：沟通/写作/研究/执行/会议/评审)
    tags: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String(50)), nullable=True)
    
    # Relations to Project and Task (可选关联)
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True)
    task_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True, index=True)
    
    # Is this entry valuable for knowledge base? (是否有沉淀价值)
    is_valuable: Mapped[bool] = mapped_column(default=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="daily_logs")
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="daily_logs")
    task: Mapped[Optional["Task"]] = relationship("Task", back_populates="daily_logs")


# Import for type hints
from app.models.user import User
from app.models.project import Project
from app.models.task import Task

