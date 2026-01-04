"""
User management API routes.
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_password_hash
from app.models.user import User, Organization, Department
from app.schemas.user import (
    UserResponse, UserUpdate,
    OrganizationCreate, OrganizationResponse,
    DepartmentCreate, DepartmentResponse
)
from app.api.deps import get_current_user, get_current_org_admin, Pagination

router = APIRouter()


# ============ User Routes ============

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user information.
    """
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user information.
    """
    update_data = user_update.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    await db.commit()
    await db.refresh(current_user)
    
    return current_user


@router.get("/", response_model=List[UserResponse])
async def list_users(
    organization_id: Optional[UUID] = None,
    department_id: Optional[UUID] = None,
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    List users (organization admin only).
    """
    query = select(User)
    
    if organization_id:
        query = query.where(User.organization_id == organization_id)
    if department_id:
        query = query.where(User.department_id == department_id)
    
    query = query.offset(pagination.offset).limit(pagination.page_size)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    return users


# ============ Organization Routes ============

@router.post("/organizations", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_in: OrganizationCreate,
    current_user: User = Depends(get_current_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new organization.
    """
    # Check if code already exists
    result = await db.execute(
        select(Organization).where(Organization.code == org_in.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization code already exists"
        )
    
    org = Organization(**org_in.model_dump())
    db.add(org)
    await db.commit()
    await db.refresh(org)
    
    return org


@router.get("/organizations", response_model=List[OrganizationResponse])
async def list_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all organizations.
    """
    result = await db.execute(
        select(Organization).where(Organization.is_active == True)
    )
    return result.scalars().all()


@router.get("/organizations/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get organization by ID.
    """
    result = await db.execute(
        select(Organization).where(Organization.id == org_id)
    )
    org = result.scalar_one_or_none()
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    return org


# ============ Department Routes ============

@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    dept_in: DepartmentCreate,
    current_user: User = Depends(get_current_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new department.
    """
    dept = Department(**dept_in.model_dump())
    db.add(dept)
    await db.commit()
    await db.refresh(dept)
    
    return dept


@router.get("/departments", response_model=List[DepartmentResponse])
async def list_departments(
    organization_id: Optional[UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List departments.
    """
    query = select(Department).where(Department.is_active == True)
    
    if organization_id:
        query = query.where(Department.organization_id == organization_id)
    
    result = await db.execute(query)
    return result.scalars().all()

