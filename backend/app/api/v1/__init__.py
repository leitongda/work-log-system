"""
API v1 routes.
"""
from fastapi import APIRouter

from app.api.v1 import auth, users, daily_logs, tasks, projects, knowledge, reports, statistics

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(users.router, prefix="/users", tags=["用户管理"])
api_router.include_router(daily_logs.router, prefix="/daily-logs", tags=["每日记录"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["任务管理"])
api_router.include_router(projects.router, prefix="/projects", tags=["项目管理"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["知识库"])
api_router.include_router(reports.router, prefix="/reports", tags=["报告中心"])
api_router.include_router(statistics.router, prefix="/statistics", tags=["统计分析"])

