"""
Daily Log API routes - the core record unit.
"""
from datetime import date, timedelta
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.models.daily_log import DailyLog, LogStatus
from app.models.project import Project
from app.models.task import Task
from app.schemas.daily_log import (
    DailyLogCreate, DailyLogUpdate, DailyLogResponse, DailyLogList, DailyLogStats
)
from app.api.deps import get_current_user, Pagination
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=DailyLogResponse, status_code=status.HTTP_201_CREATED)
async def create_daily_log(
    log_in: DailyLogCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new daily log entry.
    
    核心原则：做了什么 → 产出是什么 → 下一步是什么 → 风险是什么
    """
    log = DailyLog(
        **log_in.model_dump(),
        user_id=current_user.id
    )
    
    db.add(log)
    await db.commit()
    await db.refresh(log)
    
    return await _enrich_log_response(log, db)


@router.get("/", response_model=DailyLogList)
async def list_daily_logs(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    project_id: Optional[UUID] = None,
    status: Optional[LogStatus] = None,
    tag: Optional[str] = None,
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List daily log entries with filters.
    """
    query = select(DailyLog).where(DailyLog.user_id == current_user.id)
    count_query = select(func.count(DailyLog.id)).where(DailyLog.user_id == current_user.id)
    
    # Apply filters
    if start_date:
        query = query.where(DailyLog.log_date >= start_date)
        count_query = count_query.where(DailyLog.log_date >= start_date)
    if end_date:
        query = query.where(DailyLog.log_date <= end_date)
        count_query = count_query.where(DailyLog.log_date <= end_date)
    if project_id:
        query = query.where(DailyLog.project_id == project_id)
        count_query = count_query.where(DailyLog.project_id == project_id)
    if status:
        query = query.where(DailyLog.status == status)
        count_query = count_query.where(DailyLog.status == status)
    if tag:
        query = query.where(DailyLog.tags.contains([tag]))
        count_query = count_query.where(DailyLog.tags.contains([tag]))
    
    # Order by date desc
    query = query.order_by(DailyLog.log_date.desc(), DailyLog.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    # Execute queries
    result = await db.execute(query)
    logs = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # Enrich responses
    enriched_logs = [await _enrich_log_response(log, db) for log in logs]
    
    return DailyLogList(
        items=enriched_logs,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size
    )


@router.get("/today", response_model=List[DailyLogResponse])
async def get_today_logs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get today's log entries.
    """
    today = date.today()
    
    result = await db.execute(
        select(DailyLog)
        .where(and_(
            DailyLog.user_id == current_user.id,
            DailyLog.log_date == today
        ))
        .order_by(DailyLog.created_at.desc())
    )
    logs = result.scalars().all()
    
    return [await _enrich_log_response(log, db) for log in logs]


@router.get("/stats", response_model=DailyLogStats)
async def get_daily_stats(
    log_date: date = Query(default_factory=date.today),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get statistics for a specific date.
    """
    result = await db.execute(
        select(DailyLog)
        .where(and_(
            DailyLog.user_id == current_user.id,
            DailyLog.log_date == log_date
        ))
    )
    logs = result.scalars().all()
    
    # Calculate stats
    total_hours = sum(log.time_spent or 0 for log in logs)
    done_count = sum(1 for log in logs if log.status == LogStatus.DONE)
    in_progress_count = sum(1 for log in logs if log.status == LogStatus.IN_PROGRESS)
    blocked_count = sum(1 for log in logs if log.status == LogStatus.BLOCKED)
    
    # Group by project
    by_project = {}
    for log in logs:
        project_name = "无项目"
        if log.project_id:
            proj_result = await db.execute(
                select(Project.name).where(Project.id == log.project_id)
            )
            project_name = proj_result.scalar() or "无项目"
        
        if project_name not in by_project:
            by_project[project_name] = 0
        by_project[project_name] += float(log.time_spent or 0)
    
    # Group by tag
    by_tag = {}
    for log in logs:
        for tag in (log.tags or []):
            if tag not in by_tag:
                by_tag[tag] = 0
            by_tag[tag] += float(log.time_spent or 0)
    
    return DailyLogStats(
        date=log_date,
        total_hours=total_hours,
        done_count=done_count,
        in_progress_count=in_progress_count,
        blocked_count=blocked_count,
        by_project=by_project,
        by_tag=by_tag
    )


@router.get("/{log_id}", response_model=DailyLogResponse)
async def get_daily_log(
    log_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific daily log entry.
    """
    result = await db.execute(
        select(DailyLog).where(
            and_(DailyLog.id == log_id, DailyLog.user_id == current_user.id)
        )
    )
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Daily log not found"
        )
    
    return await _enrich_log_response(log, db)


@router.put("/{log_id}", response_model=DailyLogResponse)
async def update_daily_log(
    log_id: UUID,
    log_update: DailyLogUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a daily log entry.
    """
    result = await db.execute(
        select(DailyLog).where(
            and_(DailyLog.id == log_id, DailyLog.user_id == current_user.id)
        )
    )
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Daily log not found"
        )
    
    update_data = log_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(log, field, value)
    
    await db.commit()
    await db.refresh(log)
    
    return await _enrich_log_response(log, db)


@router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_daily_log(
    log_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a daily log entry.
    """
    result = await db.execute(
        select(DailyLog).where(
            and_(DailyLog.id == log_id, DailyLog.user_id == current_user.id)
        )
    )
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Daily log not found"
        )
    
    await db.delete(log)
    await db.commit()


async def _enrich_log_response(log: DailyLog, db: AsyncSession) -> DailyLogResponse:
    """Enrich log response with related data."""
    project_name = None
    task_title = None
    
    if log.project_id:
        result = await db.execute(
            select(Project.name).where(Project.id == log.project_id)
        )
        project_name = result.scalar()
    
    if log.task_id:
        result = await db.execute(
            select(Task.title).where(Task.id == log.task_id)
        )
        task_title = result.scalar()
    
    return DailyLogResponse(
        id=log.id,
        user_id=log.user_id,
        log_date=log.log_date,
        content=log.content,
        output=log.output,
        time_spent=log.time_spent,
        status=log.status,
        blocker=log.blocker,
        next_step=log.next_step,
        tags=log.tags,
        project_id=log.project_id,
        task_id=log.task_id,
        is_valuable=log.is_valuable,
        created_at=log.created_at,
        updated_at=log.updated_at,
        project_name=project_name,
        task_title=task_title
    )

