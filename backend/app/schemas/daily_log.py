"""
Daily Log Pydantic schemas.
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.daily_log import LogStatus


class DailyLogBase(BaseModel):
    """Base daily log schema."""
    log_date: date
    content: str = Field(..., min_length=1, description="工作内容（What）")
    output: Optional[str] = Field(None, description="产出/链接（文档/PR/会议纪要）")
    time_spent: Optional[Decimal] = Field(None, ge=0, le=24, description="耗时（小时）")
    status: LogStatus = LogStatus.DONE
    blocker: Optional[str] = Field(None, description="阻塞点（是什么、需要谁）")
    next_step: Optional[str] = Field(None, description="下一步")
    tags: Optional[List[str]] = Field(None, description="标签：沟通/写作/研究/执行/会议/评审")
    project_id: Optional[UUID] = None
    task_id: Optional[UUID] = None


class DailyLogCreate(DailyLogBase):
    """Schema for creating a daily log entry."""
    pass


class DailyLogUpdate(BaseModel):
    """Schema for updating a daily log entry."""
    content: Optional[str] = Field(None, min_length=1)
    output: Optional[str] = None
    time_spent: Optional[Decimal] = Field(None, ge=0, le=24)
    status: Optional[LogStatus] = None
    blocker: Optional[str] = None
    next_step: Optional[str] = None
    tags: Optional[List[str]] = None
    project_id: Optional[UUID] = None
    task_id: Optional[UUID] = None
    is_valuable: Optional[bool] = None


class DailyLogResponse(DailyLogBase):
    """Schema for daily log response."""
    id: UUID
    user_id: UUID
    is_valuable: bool
    created_at: datetime
    updated_at: datetime
    
    # Nested info
    project_name: Optional[str] = None
    task_title: Optional[str] = None

    class Config:
        from_attributes = True


class DailyLogList(BaseModel):
    """Schema for paginated daily log list."""
    items: List[DailyLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DailyLogStats(BaseModel):
    """Schema for daily log statistics."""
    date: date
    total_hours: Decimal
    done_count: int
    in_progress_count: int
    blocked_count: int
    by_project: dict
    by_tag: dict

