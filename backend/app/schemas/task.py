"""
Task Pydantic schemas.
"""
from datetime import datetime, date
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.task import TaskPriority, TaskStatus


class TaskBase(BaseModel):
    """Base task schema."""
    title: str = Field(..., min_length=1, max_length=500, description="任务标题（动词开头）")
    description: Optional[str] = None
    project_id: Optional[UUID] = None
    priority: TaskPriority = TaskPriority.P2
    due_date: Optional[date] = None
    definition_of_done: Optional[str] = Field(None, description="验收标准")
    dependencies: Optional[str] = Field(None, description="依赖/风险")
    estimated_hours: Optional[int] = Field(None, ge=0)


class TaskCreate(TaskBase):
    """Schema for creating a task."""
    assignee_id: Optional[UUID] = None


class TaskUpdate(BaseModel):
    """Schema for updating a task."""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    project_id: Optional[UUID] = None
    assignee_id: Optional[UUID] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[date] = None
    definition_of_done: Optional[str] = None
    dependencies: Optional[str] = None
    output_links: Optional[List[str]] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    estimated_hours: Optional[int] = Field(None, ge=0)


class TaskResponse(TaskBase):
    """Schema for task response."""
    id: UUID
    assignee_id: Optional[UUID] = None
    creator_id: UUID
    status: TaskStatus
    output_links: Optional[List[str]] = None
    progress: int
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    
    # Nested info
    project_name: Optional[str] = None
    assignee_name: Optional[str] = None
    creator_name: Optional[str] = None

    class Config:
        from_attributes = True


class TaskList(BaseModel):
    """Schema for paginated task list."""
    items: List[TaskResponse]
    total: int
    page: int
    page_size: int


class TaskKanbanColumn(BaseModel):
    """Schema for kanban column."""
    status: TaskStatus
    tasks: List[TaskResponse]
    count: int

