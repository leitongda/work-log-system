"""
Aggregator service for generating reports from daily logs.
"""
from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.daily_log import DailyLog, LogStatus
from app.models.project import Project
from app.models.report import Report, ReportType


class AggregatorService:
    """Service for aggregating daily logs into reports."""
    
    @staticmethod
    async def aggregate_weekly(
        db: AsyncSession,
        user_id: UUID,
        week_start: date
    ) -> Dict[str, Any]:
        """Aggregate daily logs for a week."""
        week_end = week_start + timedelta(days=6)
        
        # Get all logs for the week
        result = await db.execute(
            select(DailyLog).where(
                and_(
                    DailyLog.user_id == user_id,
                    DailyLog.log_date >= week_start,
                    DailyLog.log_date <= week_end
                )
            ).order_by(DailyLog.log_date)
        )
        logs = result.scalars().all()
        
        # Initialize aggregation containers
        completed = []
        in_progress = []
        blockers = set()
        time_by_project = {}
        time_by_tag = {}
        total_hours = 0
        
        # Process each log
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
            
            # Aggregate by project
            if project_name not in time_by_project:
                time_by_project[project_name] = 0
            time_by_project[project_name] += hours
            
            # Aggregate by tag
            for tag in (log.tags or []):
                if tag not in time_by_tag:
                    time_by_tag[tag] = 0
                time_by_tag[tag] += hours
            
            # Categorize by status
            if log.status == LogStatus.DONE:
                completed.append({
                    "date": str(log.log_date),
                    "content": log.content,
                    "output": log.output,
                    "project": project_name,
                    "hours": hours
                })
            elif log.status == LogStatus.IN_PROGRESS:
                in_progress.append({
                    "date": str(log.log_date),
                    "content": log.content,
                    "next_step": log.next_step,
                    "project": project_name
                })
            
            # Collect blockers
            if log.blocker:
                blockers.add(log.blocker)
        
        return {
            "completed": completed,
            "in_progress": in_progress,
            "blockers": list(blockers),
            "time_stats": {
                "total_hours": round(total_hours, 2),
                "by_project": {k: round(v, 2) for k, v in time_by_project.items()},
                "by_tag": {k: round(v, 2) for k, v in time_by_tag.items()}
            }
        }
    
    @staticmethod
    async def aggregate_monthly(
        db: AsyncSession,
        user_id: UUID,
        year: int,
        month: int
    ) -> Dict[str, Any]:
        """Aggregate weekly reports for a month."""
        # Get first and last day of month
        month_start = date(year, month, 1)
        if month == 12:
            month_end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            month_end = date(year, month + 1, 1) - timedelta(days=1)
        
        # Get all weekly reports for the month
        result = await db.execute(
            select(Report).where(
                and_(
                    Report.user_id == user_id,
                    Report.report_type == ReportType.WEEKLY,
                    Report.period_start >= month_start,
                    Report.period_end <= month_end
                )
            ).order_by(Report.period_start)
        )
        weekly_reports = result.scalars().all()
        
        # Aggregate from weekly reports
        all_completed = []
        all_in_progress = []
        all_blockers = set()
        total_hours = 0
        time_by_project = {}
        
        for report in weekly_reports:
            auto_content = report.auto_content or {}
            
            # Merge completed
            all_completed.extend(auto_content.get("completed", []))
            
            # Merge in progress (take latest)
            all_in_progress = auto_content.get("in_progress", [])
            
            # Merge blockers
            all_blockers.update(auto_content.get("blockers", []))
            
            # Merge time stats
            time_stats = auto_content.get("time_stats", {})
            total_hours += time_stats.get("total_hours", 0)
            
            for project, hours in time_stats.get("by_project", {}).items():
                if project not in time_by_project:
                    time_by_project[project] = 0
                time_by_project[project] += hours
        
        return {
            "completed": all_completed,
            "in_progress": all_in_progress,
            "blockers": list(all_blockers),
            "time_stats": {
                "total_hours": round(total_hours, 2),
                "by_project": {k: round(v, 2) for k, v in time_by_project.items()}
            },
            "weekly_reports_count": len(weekly_reports)
        }
    
    @staticmethod
    async def aggregate_quarterly(
        db: AsyncSession,
        user_id: UUID,
        year: int,
        quarter: int
    ) -> Dict[str, Any]:
        """Aggregate monthly reports for a quarter."""
        # Get months in quarter
        start_month = (quarter - 1) * 3 + 1
        months = [start_month, start_month + 1, start_month + 2]
        
        quarter_start = date(year, start_month, 1)
        if quarter == 4:
            quarter_end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            quarter_end = date(year, start_month + 3, 1) - timedelta(days=1)
        
        # Get all monthly reports for the quarter
        result = await db.execute(
            select(Report).where(
                and_(
                    Report.user_id == user_id,
                    Report.report_type == ReportType.MONTHLY,
                    Report.period_start >= quarter_start,
                    Report.period_end <= quarter_end
                )
            ).order_by(Report.period_start)
        )
        monthly_reports = result.scalars().all()
        
        # Aggregate from monthly reports
        total_hours = 0
        time_by_project = {}
        highlights = []
        
        for report in monthly_reports:
            auto_content = report.auto_content or {}
            
            time_stats = auto_content.get("time_stats", {})
            total_hours += time_stats.get("total_hours", 0)
            
            for project, hours in time_stats.get("by_project", {}).items():
                if project not in time_by_project:
                    time_by_project[project] = 0
                time_by_project[project] += hours
            
            # Extract highlights from completed items
            completed = auto_content.get("completed", [])
            if completed:
                highlights.extend(completed[:5])  # Top 5 from each month
        
        return {
            "highlights": highlights[:15],  # Top 15 overall
            "time_stats": {
                "total_hours": round(total_hours, 2),
                "by_project": {k: round(v, 2) for k, v in time_by_project.items()}
            },
            "monthly_reports_count": len(monthly_reports)
        }
    
    @staticmethod
    def get_week_number(d: date) -> int:
        """Get ISO week number for a date."""
        return d.isocalendar()[1]
    
    @staticmethod
    def get_week_dates(year: int, week: int) -> tuple[date, date]:
        """Get start and end dates for a given week number."""
        # Find the first day of the year
        jan_1 = date(year, 1, 1)
        # Find the Monday of week 1
        week_1_monday = jan_1 - timedelta(days=jan_1.weekday())
        if jan_1.weekday() > 3:  # If Jan 1 is Friday or later, week 1 starts next week
            week_1_monday += timedelta(days=7)
        
        # Calculate the Monday of the requested week
        week_start = week_1_monday + timedelta(weeks=week - 1)
        week_end = week_start + timedelta(days=6)
        
        return week_start, week_end


aggregator_service = AggregatorService()

