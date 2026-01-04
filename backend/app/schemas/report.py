"""
Report Pydantic schemas.
"""
from datetime import datetime, date
from typing import Optional, List, Any
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.report import ReportType, ReportStatus


class TimeStats(BaseModel):
    """Schema for time statistics."""
    total_hours: float
    by_project: dict  # {project_name: hours}
    by_tag: dict  # {tag: hours}


class ReportAutoContent(BaseModel):
    """Schema for auto-generated report content."""
    completed: List[dict]  # 本周产出
    in_progress: List[dict]  # 推进中
    blockers: List[str]  # 风险与阻塞
    time_stats: TimeStats  # 工时统计


class ReportManualContent(BaseModel):
    """Schema for manually edited report content."""
    next_plans: Optional[List[str]] = None  # 下周计划
    risks_support: Optional[List[str]] = None  # 风险与需要支持
    summary: Optional[str] = None  # 个人总结


class ReportBase(BaseModel):
    """Base report schema."""
    report_type: ReportType
    period_start: date
    period_end: date
    title: str = Field(..., min_length=1, max_length=200)


class ReportCreate(ReportBase):
    """Schema for creating a report."""
    manual_content: Optional[ReportManualContent] = None


class ReportUpdate(BaseModel):
    """Schema for updating a report."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    manual_content: Optional[ReportManualContent] = None
    status: Optional[ReportStatus] = None


class ReportResponse(ReportBase):
    """Schema for report response."""
    id: UUID
    user_id: UUID
    auto_content: Optional[Any] = None
    manual_content: Optional[Any] = None
    status: ReportStatus
    created_at: datetime
    updated_at: datetime
    submitted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReportList(BaseModel):
    """Schema for paginated report list."""
    items: List[ReportResponse]
    total: int
    page: int
    page_size: int


class ReportGenerate(BaseModel):
    """Schema for generating a report."""
    report_type: ReportType
    period_start: date
    period_end: date


class WeeklyReportPreview(BaseModel):
    """Schema for weekly report preview (auto-generated)."""
    week_number: int
    period_start: date
    period_end: date
    time_distribution: dict  # {project/tag: {hours, percentage}}
    completed_by_project: dict  # {project_name: [items]}
    in_progress: List[dict]
    blockers: List[str]
    suggested_next_plans: List[str]  # From next_step of last day

