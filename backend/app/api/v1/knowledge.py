"""
Knowledge base API routes.
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.models.knowledge import Knowledge, KnowledgeCategory
from app.models.project import Project
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeCreate, KnowledgeUpdate, KnowledgeResponse, KnowledgeList
)
from app.api.deps import get_current_user, Pagination

router = APIRouter()


@router.post("/", response_model=KnowledgeResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge(
    knowledge_in: KnowledgeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new knowledge entry.
    
    决策必须能回溯到"为什么这么定"
    """
    knowledge = Knowledge(
        **knowledge_in.model_dump(),
        author_id=current_user.id
    )
    
    db.add(knowledge)
    await db.commit()
    await db.refresh(knowledge)
    
    return await _enrich_knowledge_response(knowledge, db)


@router.get("/", response_model=KnowledgeList)
async def list_knowledge(
    category: Optional[KnowledgeCategory] = None,
    project_id: Optional[UUID] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List knowledge entries with filters.
    """
    # Base query - show public or user's own entries
    query = select(Knowledge).where(
        or_(Knowledge.is_public == True, Knowledge.author_id == current_user.id)
    )
    count_query = select(func.count(Knowledge.id)).where(
        or_(Knowledge.is_public == True, Knowledge.author_id == current_user.id)
    )
    
    if category:
        query = query.where(Knowledge.category == category)
        count_query = count_query.where(Knowledge.category == category)
    if project_id:
        query = query.where(Knowledge.project_id == project_id)
        count_query = count_query.where(Knowledge.project_id == project_id)
    if tag:
        query = query.where(Knowledge.tags.contains([tag]))
        count_query = count_query.where(Knowledge.tags.contains([tag]))
    if search:
        search_filter = or_(
            Knowledge.topic.ilike(f"%{search}%"),
            Knowledge.decision.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    query = query.order_by(Knowledge.updated_at.desc())
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    result = await db.execute(query)
    items = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    enriched_items = [await _enrich_knowledge_response(k, db) for k in items]
    
    return KnowledgeList(
        items=enriched_items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )


@router.get("/{knowledge_id}", response_model=KnowledgeResponse)
async def get_knowledge(
    knowledge_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific knowledge entry.
    """
    result = await db.execute(
        select(Knowledge).where(Knowledge.id == knowledge_id)
    )
    knowledge = result.scalar_one_or_none()
    
    if not knowledge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge entry not found"
        )
    
    # Check access
    if not knowledge.is_public and knowledge.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this entry"
        )
    
    # Increment view count
    knowledge.view_count += 1
    await db.commit()
    
    return await _enrich_knowledge_response(knowledge, db)


@router.put("/{knowledge_id}", response_model=KnowledgeResponse)
async def update_knowledge(
    knowledge_id: UUID,
    knowledge_update: KnowledgeUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a knowledge entry.
    """
    result = await db.execute(
        select(Knowledge).where(Knowledge.id == knowledge_id)
    )
    knowledge = result.scalar_one_or_none()
    
    if not knowledge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge entry not found"
        )
    
    if knowledge.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this entry"
        )
    
    update_data = knowledge_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(knowledge, field, value)
    
    await db.commit()
    await db.refresh(knowledge)
    
    return await _enrich_knowledge_response(knowledge, db)


@router.delete("/{knowledge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge(
    knowledge_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a knowledge entry.
    """
    result = await db.execute(
        select(Knowledge).where(Knowledge.id == knowledge_id)
    )
    knowledge = result.scalar_one_or_none()
    
    if not knowledge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge entry not found"
        )
    
    if knowledge.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this entry"
        )
    
    await db.delete(knowledge)
    await db.commit()


async def _enrich_knowledge_response(knowledge: Knowledge, db: AsyncSession) -> KnowledgeResponse:
    """Enrich knowledge response with related data."""
    author_name = None
    project_name = None
    
    result = await db.execute(
        select(User.full_name).where(User.id == knowledge.author_id)
    )
    author_name = result.scalar()
    
    if knowledge.project_id:
        result = await db.execute(
            select(Project.name).where(Project.id == knowledge.project_id)
        )
        project_name = result.scalar()
    
    return KnowledgeResponse(
        id=knowledge.id,
        topic=knowledge.topic,
        decision=knowledge.decision,
        rationale=knowledge.rationale,
        alternatives=knowledge.alternatives,
        impact=knowledge.impact,
        category=knowledge.category,
        tags=knowledge.tags,
        participants=knowledge.participants,
        project_id=knowledge.project_id,
        output_links=knowledge.output_links,
        source_type=knowledge.source_type,
        source_id=knowledge.source_id,
        author_id=knowledge.author_id,
        is_public=knowledge.is_public,
        view_count=knowledge.view_count,
        created_at=knowledge.created_at,
        updated_at=knowledge.updated_at,
        author_name=author_name,
        project_name=project_name
    )

