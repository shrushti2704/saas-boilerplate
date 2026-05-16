from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from app.models.user import User, UserOrganization, UserRole
from app.models.organization import Organization
from app.core.security import get_password_hash
from app.schemas.user import (
    OrganizationResponse, MemberResponse, InviteMemberRequest,
    OrganizationUpdateRequest, UpdateMemberRoleRequest
)
from app.db.base import generate_uuid


async def get_organization(db: AsyncSession, org_id: str) -> Organization:
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


async def update_organization(
    db: AsyncSession, org_id: str, payload: OrganizationUpdateRequest
) -> Organization:
    org = await get_organization(db, org_id)
    if payload.name:
        org.name = payload.name
    if payload.description is not None:
        org.description = payload.description
    db.add(org)
    return org


async def list_members(db: AsyncSession, org_id: str) -> list[MemberResponse]:
    result = await db.execute(
        select(UserOrganization, User)
        .join(User, UserOrganization.user_id == User.id)
        .where(
            UserOrganization.organization_id == org_id,
            UserOrganization.is_active == True,
        )
    )
    rows = result.all()
    members = []
    for membership, user in rows:
        members.append(
            MemberResponse(
                id=membership.id,
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=membership.role,
                is_active=membership.is_active,
                joined_at=membership.created_at,
            )
        )
    return members


async def invite_member(
    db: AsyncSession, org_id: str, payload: InviteMemberRequest
) -> MemberResponse:
    # Check if user exists
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user:
        # Create new user
        user = User(
            id=generate_uuid(),
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=get_password_hash(payload.password),
        )
        db.add(user)
        await db.flush()

    # Check if already a member
    existing = await db.execute(
        select(UserOrganization).where(
            UserOrganization.user_id == user.id,
            UserOrganization.organization_id == org_id,
        )
    )
    membership = existing.scalar_one_or_none()
    if membership:
        if membership.is_active:
            raise HTTPException(status_code=400, detail="User is already a member")
        membership.is_active = True
        membership.role = payload.role
    else:
        membership = UserOrganization(
            id=generate_uuid(),
            user_id=user.id,
            organization_id=org_id,
            role=payload.role,
        )
        db.add(membership)

    await db.flush()
    return MemberResponse(
        id=membership.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=membership.role,
        is_active=membership.is_active,
        joined_at=membership.created_at,
    )


async def remove_member(db: AsyncSession, org_id: str, membership_id: str) -> None:
    result = await db.execute(
        select(UserOrganization).where(
            UserOrganization.id == membership_id,
            UserOrganization.organization_id == org_id,
        )
    )
    membership = result.scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=404, detail="Member not found")
    membership.is_active = False
    db.add(membership)


async def update_member_role(
    db: AsyncSession, org_id: str, membership_id: str, payload: UpdateMemberRoleRequest
) -> MemberResponse:
    result = await db.execute(
        select(UserOrganization, User)
        .join(User, UserOrganization.user_id == User.id)
        .where(
            UserOrganization.id == membership_id,
            UserOrganization.organization_id == org_id,
            UserOrganization.is_active == True,
        )
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Member not found")

    membership, user = row
    membership.role = payload.role
    db.add(membership)

    return MemberResponse(
        id=membership.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=membership.role,
        is_active=membership.is_active,
        joined_at=membership.created_at,
    )
