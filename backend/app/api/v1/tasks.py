"""
Task management API routes.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.core.database import get_db
from app.models.task import Task, TaskStatus, TaskPriority
from app.models.project import Project
from app.models.user import User
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse, TaskList, TaskKanbanColumn
)
from app.api.deps import get_current_user, Pagination

router = APIRouter()


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new task.
    
    任务标题使用动词开头：整理/撰写/对齐/推进/复盘
    """
    task = Task(
        **task_in.model_dump(),
        creator_id=current_user.id,
        status=TaskStatus.TODO
    )
    
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    return await _enrich_task_response(task, db)


@router.get("/", response_model=TaskList)
async def list_tasks(
    project_id: Optional[UUID] = None,
    assignee_id: Optional[UUID] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    my_tasks: bool = Query(False, description="Only show my tasks"),
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List tasks with filters.
    """
    query = select(Task)
    count_query = select(func.count(Task.id))
    
    # Apply filters
    if my_tasks:
        query = query.where(
            or_(Task.assignee_id == current_user.id, Task.creator_id == current_user.id)
        )
        count_query = count_query.where(
            or_(Task.assignee_id == current_user.id, Task.creator_id == current_user.id)
        )
    
    if project_id:
        query = query.where(Task.project_id == project_id)
        count_query = count_query.where(Task.project_id == project_id)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)
        count_query = count_query.where(Task.assignee_id == assignee_id)
    if status:
        query = query.where(Task.status == status)
        count_query = count_query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
        count_query = count_query.where(Task.priority == priority)
    
    # Order by priority and due date
    query = query.order_by(Task.priority.asc(), Task.due_date.asc().nullslast())
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    # Execute queries
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # Enrich responses
    enriched_tasks = [await _enrich_task_response(task, db) for task in tasks]
    
    return TaskList(
        items=enriched_tasks,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )


@router.get("/kanban", response_model=List[TaskKanbanColumn])
async def get_kanban_view(
    project_id: Optional[UUID] = None,
    my_tasks: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get tasks in kanban view format.
    
    看板视图：待办 / 进行中 / 待验收 / 已完成
    """
    columns = []
    
    for task_status in [TaskStatus.TODO, TaskStatus.DOING, TaskStatus.REVIEW, TaskStatus.DONE]:
        query = select(Task).where(Task.status == task_status)
        
        if my_tasks:
            query = query.where(
                or_(Task.assignee_id == current_user.id, Task.creator_id == current_user.id)
            )
        if project_id:
            query = query.where(Task.project_id == project_id)
        
        query = query.order_by(Task.priority.asc(), Task.due_date.asc().nullslast())
        
        result = await db.execute(query)
        tasks = result.scalars().all()
        
        enriched_tasks = [await _enrich_task_response(task, db) for task in tasks]
        
        columns.append(TaskKanbanColumn(
            status=task_status,
            tasks=enriched_tasks,
            count=len(enriched_tasks)
        ))
    
    return columns


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific task.
    """
    result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return await _enrich_task_response(task, db)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    task_update: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a task.
    """
    result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    update_data = task_update.model_dump(exclude_unset=True)
    
    # Handle status change to DONE
    if update_data.get("status") == TaskStatus.DONE and task.status != TaskStatus.DONE:
        update_data["completed_at"] = datetime.utcnow()
        update_data["progress"] = 100
    
    for field, value in update_data.items():
        setattr(task, field, value)
    
    await db.commit()
    await db.refresh(task)
    
    return await _enrich_task_response(task, db)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a task.
    """
    result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Only creator or assignee can delete
    if task.creator_id != current_user.id and task.assignee_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this task"
        )
    
    await db.delete(task)
    await db.commit()


async def _enrich_task_response(task: Task, db: AsyncSession) -> TaskResponse:
    """Enrich task response with related data."""
    project_name = None
    assignee_name = None
    creator_name = None
    
    if task.project_id:
        result = await db.execute(
            select(Project.name).where(Project.id == task.project_id)
        )
        project_name = result.scalar()
    
    if task.assignee_id:
        result = await db.execute(
            select(User.full_name).where(User.id == task.assignee_id)
        )
        assignee_name = result.scalar()
    
    result = await db.execute(
        select(User.full_name).where(User.id == task.creator_id)
    )
    creator_name = result.scalar()
    
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        project_id=task.project_id,
        assignee_id=task.assignee_id,
        creator_id=task.creator_id,
        priority=task.priority,
        status=task.status,
        due_date=task.due_date,
        definition_of_done=task.definition_of_done,
        dependencies=task.dependencies,
        output_links=task.output_links,
        progress=task.progress,
        estimated_hours=task.estimated_hours,
        created_at=task.created_at,
        updated_at=task.updated_at,
        completed_at=task.completed_at,
        project_name=project_name,
        assignee_name=assignee_name,
        creator_name=creator_name
    )

