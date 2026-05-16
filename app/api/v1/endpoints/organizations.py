from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import get_current_active_user, require_admin, get_user_org_context
from app.models.user import User, UserOrganization
from app.schemas.user import (
    OrganizationResponse, OrganizationUpdateRequest,
    MemberResponse, InviteMemberRequest, UpdateMemberRoleRequest
)
from app.services import org_service

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get(
    "/me",
    response_model=OrganizationResponse,
    summary="Get current user's organization",
)
async def get_my_org(
    ctx: tuple[User, UserOrganization] = Depends(get_user_org_context),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    org = await org_service.get_organization(db, membership.organization_id)
    return org


@router.put(
    "/me",
    response_model=OrganizationResponse,
    summary="Update organization details (Admin only)",
)
async def update_my_org(
    payload: OrganizationUpdateRequest,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await org_service.update_organization(db, membership.organization_id, payload)


@router.get(
    "/me/members",
    response_model=list[MemberResponse],
    summary="List organization members (Admin only)",
)
async def list_members(
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await org_service.list_members(db, membership.organization_id)


@router.post(
    "/me/members",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a new member to the organization (Admin only)",
)
async def invite_member(
    payload: InviteMemberRequest,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await org_service.invite_member(db, membership.organization_id, payload)


@router.put(
    "/me/members/{membership_id}/role",
    response_model=MemberResponse,
    summary="Update a member's role (Admin only)",
)
async def update_member_role(
    membership_id: str,
    payload: UpdateMemberRoleRequest,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await org_service.update_member_role(
        db, membership.organization_id, membership_id, payload
    )


@router.delete(
    "/me/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a member from the organization (Admin only)",
)
async def remove_member(
    membership_id: str,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    await org_service.remove_member(db, membership.organization_id, membership_id)
