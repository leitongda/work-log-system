"""
Report model - weekly/monthly/quarterly/yearly reports with auto-aggregation support.
"""
import uuid
from datetime import datetime, date
from typing import Optional
from sqlalchemy import String, ForeignKey, DateTime, Date, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.core.database import Base


class ReportType(str, enum.Enum):
    """Report type values."""
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class ReportStatus(str, enum.Enum):
    """Report status values."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"


class Report(Base):
    """
    Report model - supports automatic aggregation from daily logs.
    
    汇总层级：日报 → 周报 → 月报 → 季报 → 年报
    """
    __tablename__ = "reports"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # Report type
    report_type: Mapped[ReportType] = mapped_column(
        SQLEnum(ReportType, name="report_type"),
        nullable=False,
        index=True
    )
    
    # Period covered
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    
    # Title (e.g., "第15周 周报 (04.08 - 04.14)")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    
    # Auto-generated content from daily logs
    # Format: {
    #   "completed": [...],  # 本周产出
    #   "in_progress": [...],  # 推进中
    #   "blockers": [...],  # 风险与阻塞
    #   "time_stats": {...},  # 工时统计
    # }
    auto_content: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Manually edited content
    # Format: {
    #   "next_plans": [...],  # 下周计划
    #   "risks_support": [...],  # 风险与需要支持
    #   "summary": "...",  # 个人总结
    # }
    manual_content: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Status
    status: Mapped[ReportStatus] = mapped_column(
        SQLEnum(ReportStatus, name="report_status"),
        default=ReportStatus.DRAFT,
        nullable=False
    )
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="reports")


# Import for type hints
from app.models.user import User

