from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException

from app.models.project import Project
from app.schemas.project import ProjectCreateRequest, ProjectUpdateRequest, ProjectListResponse, ProjectResponse
from app.db.base import generate_uuid


async def list_projects(
    db: AsyncSession, org_id: str, skip: int = 0, limit: int = 20
) -> ProjectListResponse:
    """ALWAYS filters by org_id — tenant isolation enforced here."""
    count_result = await db.execute(
        select(func.count(Project.id)).where(Project.organization_id == org_id)
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(Project)
        .where(Project.organization_id == org_id)
        .offset(skip)
        .limit(limit)
        .order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()

    return ProjectListResponse(
        items=[ProjectResponse.model_validate(p) for p in projects],
        total=total,
    )


async def get_project(db: AsyncSession, org_id: str, project_id: str) -> Project:
    """Fetches by BOTH org_id AND project_id — cross-tenant access impossible."""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == org_id,  # ← tenant guard
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def create_project(
    db: AsyncSession, org_id: str, payload: ProjectCreateRequest
) -> Project:
    project = Project(
        id=generate_uuid(),
        organization_id=org_id,
        name=payload.name,
        description=payload.description,
        status=payload.status,
    )
    db.add(project)
    await db.flush()
    return project


async def update_project(
    db: AsyncSession, org_id: str, project_id: str, payload: ProjectUpdateRequest
) -> Project:
    project = await get_project(db, org_id, project_id)
    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    if payload.status is not None:
        project.status = payload.status
    db.add(project)
    return project


async def delete_project(db: AsyncSession, org_id: str, project_id: str) -> None:
    project = await get_project(db, org_id, project_id)
    await db.delete(project)
