"""
Report generation API routes - weekly/monthly/quarterly/yearly reports.
"""
from datetime import date, datetime, timedelta
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.models.report import Report, ReportType, ReportStatus
from app.models.daily_log import DailyLog, LogStatus
from app.models.project import Project
from app.models.user import User
from app.schemas.report import (
    ReportCreate, ReportUpdate, ReportResponse, ReportList,
    ReportGenerate, WeeklyReportPreview, TimeStats, ReportAutoContent
)
from app.api.deps import get_current_user, Pagination

router = APIRouter()


@router.post("/generate", response_model=ReportResponse)
async def generate_report(
    report_gen: ReportGenerate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate a report by aggregating daily logs.
    
    汇总层级：日报 → 周报 → 月报 → 季报 → 年报
    """
    # Check if report already exists
    existing = await db.execute(
        select(Report).where(
            and_(
                Report.user_id == current_user.id,
                Report.report_type == report_gen.report_type,
                Report.period_start == report_gen.period_start,
                Report.period_end == report_gen.period_end
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report for this period already exists"
        )
    
    # Generate auto content from daily logs
    auto_content = await _generate_auto_content(
        db, current_user.id, report_gen.period_start, report_gen.period_end
    )
    
    # Generate title
    title = _generate_title(report_gen.report_type, report_gen.period_start, report_gen.period_end)
    
    report = Report(
        user_id=current_user.id,
        report_type=report_gen.report_type,
        period_start=report_gen.period_start,
        period_end=report_gen.period_end,
        title=title,
        auto_content=auto_content,
        status=ReportStatus.DRAFT
    )
    
    db.add(report)
    await db.commit()
    await db.refresh(report)
    
    return report


@router.get("/preview/weekly", response_model=WeeklyReportPreview)
async def preview_weekly_report(
    week_start: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Preview auto-generated weekly report content.
    
    周报自动生成预览：
    - 本周工时分布
    - 本周产出（按项目）
    - 推进中的工作
    - 风险与阻塞
    """
    if not week_start:
        # Default to current week's Monday
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
    
    week_end = week_start + timedelta(days=6)
    week_number = week_start.isocalendar()[1]
    
    # Get daily logs for the week
    logs = await _get_logs_in_period(db, current_user.id, week_start, week_end)
    
    # Calculate time distribution
    time_by_project = {}
    time_by_tag = {}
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
        
        if project_name not in time_by_project:
            time_by_project[project_name] = 0
        time_by_project[project_name] += hours
        
        # By tag
        for tag in (log.tags or []):
            if tag not in time_by_tag:
                time_by_tag[tag] = 0
            time_by_tag[tag] += hours
    
    # Calculate percentages
    time_distribution = {}
    for name, hours in time_by_project.items():
        pct = (hours / total_hours * 100) if total_hours > 0 else 0
        time_distribution[name] = {"hours": hours, "percentage": round(pct, 1)}
    
    # Group completed items by project
    completed_by_project = {}
    for log in logs:
        if log.status == LogStatus.DONE:
            project_name = "无项目"
            if log.project_id:
                proj_result = await db.execute(
                    select(Project.name).where(Project.id == log.project_id)
                )
                project_name = proj_result.scalar() or "无项目"
            
            if project_name not in completed_by_project:
                completed_by_project[project_name] = []
            completed_by_project[project_name].append({
                "content": log.content,
                "output": log.output
            })
    
    # Get in-progress items
    in_progress = [
        {"content": log.content, "next_step": log.next_step}
        for log in logs if log.status == LogStatus.IN_PROGRESS
    ]
    
    # Get blockers
    blockers = [
        log.blocker for log in logs
        if log.blocker and log.status == LogStatus.BLOCKED
    ]
    
    # Get suggested next plans from last day's next_step
    last_day_logs = [log for log in logs if log.log_date == week_end]
    suggested_next = [
        log.next_step for log in last_day_logs
        if log.next_step
    ]
    
    return WeeklyReportPreview(
        week_number=week_number,
        period_start=week_start,
        period_end=week_end,
        time_distribution=time_distribution,
        completed_by_project=completed_by_project,
        in_progress=in_progress,
        blockers=blockers,
        suggested_next_plans=suggested_next
    )


@router.get("/", response_model=ReportList)
async def list_reports(
    report_type: Optional[ReportType] = None,
    status: Optional[ReportStatus] = None,
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List reports.
    """
    query = select(Report).where(Report.user_id == current_user.id)
    count_query = select(func.count(Report.id)).where(Report.user_id == current_user.id)
    
    if report_type:
        query = query.where(Report.report_type == report_type)
        count_query = count_query.where(Report.report_type == report_type)
    if status:
        query = query.where(Report.status == status)
        count_query = count_query.where(Report.status == status)
    
    query = query.order_by(Report.period_start.desc())
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    result = await db.execute(query)
    reports = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return ReportList(
        items=reports,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific report.
    """
    result = await db.execute(
        select(Report).where(
            and_(Report.id == report_id, Report.user_id == current_user.id)
        )
    )
    report = result.scalar_one_or_none()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    return report


@router.put("/{report_id}", response_model=ReportResponse)
async def update_report(
    report_id: UUID,
    report_update: ReportUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a report (add manual content).
    """
    result = await db.execute(
        select(Report).where(
            and_(Report.id == report_id, Report.user_id == current_user.id)
        )
    )
    report = result.scalar_one_or_none()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    update_data = report_update.model_dump(exclude_unset=True)
    
    # Handle manual_content update
    if "manual_content" in update_data and update_data["manual_content"]:
        manual_content = update_data["manual_content"]
        if hasattr(manual_content, 'model_dump'):
            update_data["manual_content"] = manual_content.model_dump()
    
    # Handle status change to submitted
    if update_data.get("status") == ReportStatus.SUBMITTED:
        update_data["submitted_at"] = datetime.utcnow()
    
    for field, value in update_data.items():
        setattr(report, field, value)
    
    await db.commit()
    await db.refresh(report)
    
    return report


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a report.
    """
    result = await db.execute(
        select(Report).where(
            and_(Report.id == report_id, Report.user_id == current_user.id)
        )
    )
    report = result.scalar_one_or_none()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    await db.delete(report)
    await db.commit()


async def _get_logs_in_period(
    db: AsyncSession,
    user_id: UUID,
    start_date: date,
    end_date: date
) -> List[DailyLog]:
    """Get daily logs within a period."""
    result = await db.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == user_id,
                DailyLog.log_date >= start_date,
                DailyLog.log_date <= end_date
            )
        ).order_by(DailyLog.log_date.asc())
    )
    return result.scalars().all()


async def _generate_auto_content(
    db: AsyncSession,
    user_id: UUID,
    start_date: date,
    end_date: date
) -> dict:
    """Generate auto content from daily logs."""
    logs = await _get_logs_in_period(db, user_id, start_date, end_date)
    
    completed = []
    in_progress = []
    blockers = []
    time_by_project = {}
    time_by_tag = {}
    total_hours = 0
    
    for log in logs:
        hours = float(log.time_spent or 0)
        total_hours += hours
        
        # Get project name
        project_name = "无项目"
        if log.project_id:
            proj_result = await db.execute(
                select(Project.name).where(Project.id == log.project_id)
            )
            project_name = proj_result.scalar() or "无项目"
        
        # Time stats
        if project_name not in time_by_project:
            time_by_project[project_name] = 0
        time_by_project[project_name] += hours
        
        for tag in (log.tags or []):
            if tag not in time_by_tag:
                time_by_tag[tag] = 0
            time_by_tag[tag] += hours
        
        # Categorize by status
        if log.status == LogStatus.DONE:
            completed.append({
                "content": log.content,
                "output": log.output,
                "project": project_name
            })
        elif log.status == LogStatus.IN_PROGRESS:
            in_progress.append({
                "content": log.content,
                "next_step": log.next_step,
                "project": project_name
            })
        
        if log.blocker:
            blockers.append(log.blocker)
    
    return {
        "completed": completed,
        "in_progress": in_progress,
        "blockers": list(set(blockers)),  # Remove duplicates
        "time_stats": {
            "total_hours": total_hours,
            "by_project": time_by_project,
            "by_tag": time_by_tag
        }
    }


def _generate_title(report_type: ReportType, start: date, end: date) -> str:
    """Generate report title."""
    if report_type == ReportType.WEEKLY:
        week_num = start.isocalendar()[1]
        return f"第{week_num}周 周报 ({start.strftime('%m.%d')} - {end.strftime('%m.%d')})"
    elif report_type == ReportType.MONTHLY:
        return f"{start.year}年{start.month}月 月报"
    elif report_type == ReportType.QUARTERLY:
        quarter = (start.month - 1) // 3 + 1
        return f"{start.year}年Q{quarter} 季报"
    elif report_type == ReportType.YEARLY:
        return f"{start.year}年 年报"
    return f"报告 ({start} - {end})"

