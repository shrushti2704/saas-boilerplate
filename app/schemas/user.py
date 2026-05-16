from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from app.models.user import UserRole


# ─── User Schemas ─────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: EmailStr
    full_name: str


class UserResponse(UserBase):
    id: str
    is_active: bool
    is_superadmin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


# ─── Organization Schemas ─────────────────────────────────────────────────────

class OrganizationBase(BaseModel):
    name: str
    description: Optional[str] = None


class OrganizationResponse(OrganizationBase):
    id: str
    slug: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class OrganizationUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


# ─── Membership Schemas ───────────────────────────────────────────────────────

class MemberResponse(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    joined_at: datetime

    model_config = {"from_attributes": True}


class InviteMemberRequest(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = UserRole.member
    password: str


class UpdateMemberRoleRequest(BaseModel):
    role: UserRole
