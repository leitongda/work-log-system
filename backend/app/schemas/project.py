"""
Project Pydantic schemas.
"""
from datetime import datetime, date
from typing import Optional, List, Any
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.project import ProjectStatus


class MilestoneSchema(BaseModel):
    """Schema for project milestone."""
    name: str
    target_date: Optional[date] = None
    status: str = "pending"  # pending, completed
    description: Optional[str] = None


class DeliverableSchema(BaseModel):
    """Schema for project deliverable."""
    name: str
    link: Optional[str] = None
    status: str = "pending"  # pending, completed


class ProjectBase(BaseModel):
    """Base project schema."""
    name: str = Field(..., min_length=1, max_length=300)
    code: str = Field(..., min_length=1, max_length=50)
    background: Optional[str] = None
    goal: str = Field(..., min_length=1, description="目标（可量化）")
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ProjectCreate(ProjectBase):
    """Schema for creating a project."""
    organization_id: Optional[UUID] = None
    milestones: Optional[List[MilestoneSchema]] = None
    deliverables: Optional[List[DeliverableSchema]] = None


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""
    name: Optional[str] = Field(None, min_length=1, max_length=300)
    background: Optional[str] = None
    goal: Optional[str] = None
    status: Optional[ProjectStatus] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    milestones: Optional[List[MilestoneSchema]] = None
    deliverables: Optional[List[DeliverableSchema]] = None
    risks: Optional[str] = None
    retrospective: Optional[str] = None


class ProjectResponse(ProjectBase):
    """Schema for project response."""
    id: UUID
    organization_id: Optional[UUID] = None
    owner_id: UUID
    status: ProjectStatus
    progress: int
    milestones: Optional[Any] = None
    deliverables: Optional[Any] = None
    risks: Optional[str] = None
    retrospective: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    
    # Computed fields
    task_count: Optional[int] = None
    completed_task_count: Optional[int] = None
    total_hours: Optional[float] = None

    class Config:
        from_attributes = True


class ProjectList(BaseModel):
    """Schema for paginated project list."""
    items: List[ProjectResponse]
    total: int
    page: int
    page_size: int


class ProjectSummary(BaseModel):
    """Schema for project summary (auto-generated)."""
    project_id: UUID
    project_name: str
    period_start: date
    period_end: date
    total_hours: float
    participants: List[dict]  # [{name, hours}]
    main_achievements: List[str]
    milestones_status: List[dict]

