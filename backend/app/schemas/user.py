"""
User-related Pydantic schemas.
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


# ============ Token Schemas ============

class Token(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Token payload schema."""
    sub: str
    exp: datetime
    type: str


# ============ User Schemas ============

class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    full_name: str = Field(..., min_length=1, max_length=200)


class UserCreate(UserBase):
    """Schema for creating a user."""
    password: str = Field(..., min_length=6, max_length=100)
    organization_id: Optional[UUID] = None
    department_id: Optional[UUID] = None


class UserLogin(BaseModel):
    """Schema for user login."""
    username: str  # Can be username or email
    password: str


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    avatar_url: Optional[str] = None
    department_id: Optional[UUID] = None


class UserResponse(UserBase):
    """Schema for user response."""
    id: UUID
    role: str
    organization_id: Optional[UUID] = None
    department_id: Optional[UUID] = None
    is_active: bool
    is_verified: bool
    avatar_url: Optional[str] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============ Organization Schemas ============

class OrganizationBase(BaseModel):
    """Base organization schema."""
    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    """Schema for creating an organization."""
    pass


class OrganizationResponse(OrganizationBase):
    """Schema for organization response."""
    id: UUID
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Department Schemas ============

class DepartmentBase(BaseModel):
    """Base department schema."""
    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None


class DepartmentCreate(DepartmentBase):
    """Schema for creating a department."""
    organization_id: UUID
    parent_id: Optional[UUID] = None


class DepartmentResponse(DepartmentBase):
    """Schema for department response."""
    id: UUID
    organization_id: UUID
    parent_id: Optional[UUID] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

