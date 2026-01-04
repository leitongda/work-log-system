"""
Project management API routes.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.models.project import Project, ProjectStatus
from app.models.task import Task, TaskStatus
from app.models.daily_log import DailyLog
from app.models.user import User
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectResponse, ProjectList, ProjectSummary
)
from app.api.deps import get_current_user, Pagination

router = APIRouter()


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new project.
    """
    # Check if code already exists
    result = await db.execute(
        select(Project).where(Project.code == project_in.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project code already exists"
        )
    
    project_data = project_in.model_dump()
    # Convert pydantic models to dict for JSONB fields
    if project_data.get("milestones"):
        project_data["milestones"] = [m.model_dump() if hasattr(m, 'model_dump') else m for m in project_data["milestones"]]
    if project_data.get("deliverables"):
        project_data["deliverables"] = [d.model_dump() if hasattr(d, 'model_dump') else d for d in project_data["deliverables"]]
    
    project = Project(
        **project_data,
        owner_id=current_user.id,
        status=ProjectStatus.PLANNING
    )
    
    db.add(project)
    await db.commit()
    await db.refresh(project)
    
    return await _enrich_project_response(project, db)


@router.get("/", response_model=ProjectList)
async def list_projects(
    status: Optional[ProjectStatus] = None,
    organization_id: Optional[UUID] = None,
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List projects.
    """
    query = select(Project)
    count_query = select(func.count(Project.id))
    
    if status:
        query = query.where(Project.status == status)
        count_query = count_query.where(Project.status == status)
    if organization_id:
        query = query.where(Project.organization_id == organization_id)
        count_query = count_query.where(Project.organization_id == organization_id)
    
    query = query.order_by(Project.updated_at.desc())
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    result = await db.execute(query)
    projects = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    enriched_projects = [await _enrich_project_response(p, db) for p in projects]
    
    return ProjectList(
        items=enriched_projects,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific project.
    """
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    return await _enrich_project_response(project, db)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_update: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a project.
    
    项目结束后 7 天内需补齐"结果+复盘"，状态改为 Completed
    """
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    update_data = project_update.model_dump(exclude_unset=True)
    
    # Convert pydantic models to dict for JSONB fields
    if update_data.get("milestones"):
        update_data["milestones"] = [m.model_dump() if hasattr(m, 'model_dump') else m for m in update_data["milestones"]]
    if update_data.get("deliverables"):
        update_data["deliverables"] = [d.model_dump() if hasattr(d, 'model_dump') else d for d in update_data["deliverables"]]
    
    # Handle status change to COMPLETED
    if update_data.get("status") == ProjectStatus.COMPLETED and project.status != ProjectStatus.COMPLETED:
        update_data["completed_at"] = datetime.utcnow()
        update_data["progress"] = 100
    
    for field, value in update_data.items():
        setattr(project, field, value)
    
    await db.commit()
    await db.refresh(project)
    
    return await _enrich_project_response(project, db)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a project.
    """
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.owner_id != current_user.id and current_user.role not in ["super_admin", "org_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this project"
        )
    
    await db.delete(project)
    await db.commit()


@router.get("/{project_id}/summary", response_model=ProjectSummary)
async def get_project_summary(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get auto-generated project summary.
    """
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Get all daily logs for this project
    logs_result = await db.execute(
        select(DailyLog).where(DailyLog.project_id == project_id)
    )
    logs = logs_result.scalars().all()
    
    # Get all tasks for this project
    tasks_result = await db.execute(
        select(Task).where(Task.project_id == project_id)
    )
    tasks = tasks_result.scalars().all()
    
    # Calculate total hours by participant
    participant_hours = {}
    for log in logs:
        user_result = await db.execute(
            select(User.full_name).where(User.id == log.user_id)
        )
        user_name = user_result.scalar() or "Unknown"
        if user_name not in participant_hours:
            participant_hours[user_name] = 0
        participant_hours[user_name] += float(log.time_spent or 0)
    
    participants = [
        {"name": name, "hours": hours}
        for name, hours in sorted(participant_hours.items(), key=lambda x: -x[1])
    ]
    
    # Get main achievements from completed tasks
    main_achievements = [
        task.title for task in tasks if task.status == TaskStatus.DONE
    ][:10]  # Top 10
    
    return ProjectSummary(
        project_id=project.id,
        project_name=project.name,
        period_start=project.start_date or project.created_at.date(),
        period_end=project.end_date or datetime.utcnow().date(),
        total_hours=sum(participant_hours.values()),
        participants=participants,
        main_achievements=main_achievements,
        milestones_status=project.milestones or []
    )


async def _enrich_project_response(project: Project, db: AsyncSession) -> ProjectResponse:
    """Enrich project response with computed fields."""
    # Count tasks
    task_count_result = await db.execute(
        select(func.count(Task.id)).where(Task.project_id == project.id)
    )
    task_count = task_count_result.scalar() or 0
    
    completed_task_count_result = await db.execute(
        select(func.count(Task.id)).where(
            and_(Task.project_id == project.id, Task.status == TaskStatus.DONE)
        )
    )
    completed_task_count = completed_task_count_result.scalar() or 0
    
    # Calculate total hours from daily logs
    hours_result = await db.execute(
        select(func.sum(DailyLog.time_spent)).where(DailyLog.project_id == project.id)
    )
    total_hours = float(hours_result.scalar() or 0)
    
    return ProjectResponse(
        id=project.id,
        name=project.name,
        code=project.code,
        background=project.background,
        goal=project.goal,
        organization_id=project.organization_id,
        owner_id=project.owner_id,
        status=project.status,
        progress=project.progress,
        start_date=project.start_date,
        end_date=project.end_date,
        milestones=project.milestones,
        deliverables=project.deliverables,
        risks=project.risks,
        retrospective=project.retrospective,
        created_at=project.created_at,
        updated_at=project.updated_at,
        completed_at=project.completed_at,
        task_count=task_count,
        completed_task_count=completed_task_count,
        total_hours=total_hours
    )

