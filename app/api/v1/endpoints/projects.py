from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_admin, get_user_org_context
from app.models.user import User, UserOrganization
from app.schemas.project import (
    ProjectCreateRequest, ProjectUpdateRequest,
    ProjectResponse, ProjectListResponse
)
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get(
    "/",
    response_model=ProjectListResponse,
    summary="List all projects for the current organization",
    description="Returns only projects belonging to the **authenticated user's organization**. Cross-tenant access is impossible.",
)
async def list_projects(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(20, ge=1, le=100, description="Page size"),
    ctx: tuple[User, UserOrganization] = Depends(get_user_org_context),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await project_service.list_projects(db, membership.organization_id, skip, limit)


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project (Admin only)",
)
async def create_project(
    payload: ProjectCreateRequest,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await project_service.create_project(db, membership.organization_id, payload)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a specific project",
)
async def get_project(
    project_id: str,
    ctx: tuple[User, UserOrganization] = Depends(get_user_org_context),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await project_service.get_project(db, membership.organization_id, project_id)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project (Admin only)",
)
async def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    return await project_service.update_project(
        db, membership.organization_id, project_id, payload
    )


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project (Admin only)",
)
async def delete_project(
    project_id: str,
    ctx: tuple = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    current_user, membership = ctx
    await project_service.delete_project(db, membership.organization_id, project_id)
