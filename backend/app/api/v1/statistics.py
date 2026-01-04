"""
Statistics API routes - work time analysis and efficiency tracking.
"""
from datetime import date, timedelta
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from app.core.database import get_db
from app.models.daily_log import DailyLog, LogStatus
from app.models.task import Task, TaskStatus
from app.models.project import Project
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter()


class TimeDistribution(BaseModel):
    """Time distribution statistics."""
    by_project: dict
    by_tag: dict
    by_status: dict
    total_hours: float


class WeeklyComparison(BaseModel):
    """Weekly comparison statistics."""
    current_week: dict
    previous_week: dict
    change_percentage: float


class EfficiencyMetrics(BaseModel):
    """Efficiency metrics."""
    total_logs: int
    total_hours: float
    avg_hours_per_day: float
    blocked_count: int
    blocked_days: int
    completion_rate: float
    most_productive_day: Optional[str]


class DashboardStats(BaseModel):
    """Dashboard statistics."""
    today_hours: float
    today_done: int
    today_in_progress: int
    today_blocked: int
    week_hours: float
    week_done: int
    active_projects: int
    pending_tasks: int


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get dashboard statistics for the current user.
    """
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    
    # Today's stats
    today_result = await db.execute(
        select(DailyLog).where(
            and_(DailyLog.user_id == current_user.id, DailyLog.log_date == today)
        )
    )
    today_logs = today_result.scalars().all()
    
    today_hours = sum(float(log.time_spent or 0) for log in today_logs)
    today_done = sum(1 for log in today_logs if log.status == LogStatus.DONE)
    today_in_progress = sum(1 for log in today_logs if log.status == LogStatus.IN_PROGRESS)
    today_blocked = sum(1 for log in today_logs if log.status == LogStatus.BLOCKED)
    
    # Week stats
    week_result = await db.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= week_start,
                DailyLog.log_date <= today
            )
        )
    )
    week_logs = week_result.scalars().all()
    
    week_hours = sum(float(log.time_spent or 0) for log in week_logs)
    week_done = sum(1 for log in week_logs if log.status == LogStatus.DONE)
    
    # Active projects count
    active_projects_result = await db.execute(
        select(func.count(Project.id)).where(
            Project.status.in_(["planning", "active"])
        )
    )
    active_projects = active_projects_result.scalar() or 0
    
    # Pending tasks count
    pending_tasks_result = await db.execute(
        select(func.count(Task.id)).where(
            and_(
                Task.assignee_id == current_user.id,
                Task.status.in_([TaskStatus.TODO, TaskStatus.DOING])
            )
        )
    )
    pending_tasks = pending_tasks_result.scalar() or 0
    
    return DashboardStats(
        today_hours=today_hours,
        today_done=today_done,
        today_in_progress=today_in_progress,
        today_blocked=today_blocked,
        week_hours=week_hours,
        week_done=week_done,
        active_projects=active_projects,
        pending_tasks=pending_tasks
    )


@router.get("/time-distribution", response_model=TimeDistribution)
async def get_time_distribution(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=7)),
    end_date: date = Query(default_factory=date.today),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get time distribution statistics.
    
    复盘：哪些事耗时？
    """
    result = await db.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= start_date,
                DailyLog.log_date <= end_date
            )
        )
    )
    logs = result.scalars().all()
    
    by_project = {}
    by_tag = {}
    by_status = {"done": 0, "in_progress": 0, "blocked": 0}
    total_hours = 0
    
    for log in logs:
        hours = float(log.time_spent or 0)
        total_hours += hours
        
        # By project
        project_name = "无项目"
        if log.project_id:
            proj_result = await db.execute(
                select(Project.name).where(Project.id == log.project_id)
            )
            project_name = proj_result.scalar() or "无项目"
        
        if project_name not in by_project:
            by_project[project_name] = 0
        by_project[project_name] += hours
        
        # By tag
        for tag in (log.tags or []):
            if tag not in by_tag:
                by_tag[tag] = 0
            by_tag[tag] += hours
        
        # By status
        if log.status == LogStatus.DONE:
            by_status["done"] += hours
        elif log.status == LogStatus.IN_PROGRESS:
            by_status["in_progress"] += hours
        elif log.status == LogStatus.BLOCKED:
            by_status["blocked"] += hours
    
    return TimeDistribution(
        by_project=by_project,
        by_tag=by_tag,
        by_status=by_status,
        total_hours=total_hours
    )


@router.get("/efficiency", response_model=EfficiencyMetrics)
async def get_efficiency_metrics(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get efficiency metrics.
    
    复盘：哪些低效？
    """
    result = await db.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= start_date,
                DailyLog.log_date <= end_date
            )
        )
    )
    logs = result.scalars().all()
    
    total_logs = len(logs)
    total_hours = sum(float(log.time_spent or 0) for log in logs)
    
    # Days with logs
    days_with_logs = len(set(log.log_date for log in logs))
    avg_hours_per_day = total_hours / days_with_logs if days_with_logs > 0 else 0
    
    # Blocked stats
    blocked_logs = [log for log in logs if log.status == LogStatus.BLOCKED]
    blocked_count = len(blocked_logs)
    blocked_days = len(set(log.log_date for log in blocked_logs))
    
    # Completion rate
    done_count = sum(1 for log in logs if log.status == LogStatus.DONE)
    completion_rate = (done_count / total_logs * 100) if total_logs > 0 else 0
    
    # Most productive day
    hours_by_day = {}
    for log in logs:
        day_name = log.log_date.strftime("%A")
        if day_name not in hours_by_day:
            hours_by_day[day_name] = 0
        hours_by_day[day_name] += float(log.time_spent or 0)
    
    most_productive_day = max(hours_by_day, key=hours_by_day.get) if hours_by_day else None
    
    return EfficiencyMetrics(
        total_logs=total_logs,
        total_hours=total_hours,
        avg_hours_per_day=round(avg_hours_per_day, 2),
        blocked_count=blocked_count,
        blocked_days=blocked_days,
        completion_rate=round(completion_rate, 1),
        most_productive_day=most_productive_day
    )


@router.get("/weekly-comparison", response_model=WeeklyComparison)
async def get_weekly_comparison(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Compare current week with previous week.
    """
    today = date.today()
    current_week_start = today - timedelta(days=today.weekday())
    current_week_end = current_week_start + timedelta(days=6)
    previous_week_start = current_week_start - timedelta(days=7)
    previous_week_end = current_week_start - timedelta(days=1)
    
    async def get_week_stats(start: date, end: date) -> dict:
        result = await db.execute(
            select(DailyLog).where(
                and_(
                    DailyLog.user_id == current_user.id,
                    DailyLog.log_date >= start,
                    DailyLog.log_date <= end
                )
            )
        )
        logs = result.scalars().all()
        
        return {
            "total_hours": sum(float(log.time_spent or 0) for log in logs),
            "done_count": sum(1 for log in logs if log.status == LogStatus.DONE),
            "blocked_count": sum(1 for log in logs if log.status == LogStatus.BLOCKED),
            "total_logs": len(logs)
        }
    
    current = await get_week_stats(current_week_start, min(current_week_end, today))
    previous = await get_week_stats(previous_week_start, previous_week_end)
    
    # Calculate change percentage
    if previous["total_hours"] > 0:
        change = ((current["total_hours"] - previous["total_hours"]) / previous["total_hours"]) * 100
    else:
        change = 100 if current["total_hours"] > 0 else 0
    
    return WeeklyComparison(
        current_week=current,
        previous_week=previous,
        change_percentage=round(change, 1)
    )

