import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.user import User, UserOrganization, UserRole, RefreshToken
from app.models.organization import Organization
from app.core.security import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token, decode_token
)
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.db.base import generate_uuid


def _slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_-]+", "-", slug)
    return slug


async def register_user(db: AsyncSession, payload: RegisterRequest) -> TokenResponse:
    # Check email uniqueness
    result = await db.execute(select(User).where(User.email == payload.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create organization (tenant)
    base_slug = _slugify(payload.organization_name)
    slug = base_slug
    counter = 1
    while True:
        existing = await db.execute(select(Organization).where(Organization.slug == slug))
        if not existing.scalar_one_or_none():
            break
        slug = f"{base_slug}-{counter}"
        counter += 1

    org = Organization(
        id=generate_uuid(),
        name=payload.organization_name,
        slug=slug,
    )
    db.add(org)

    # Create user
    user = User(
        id=generate_uuid(),
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)

    # Create admin membership
    membership = UserOrganization(
        id=generate_uuid(),
        user_id=user.id,
        organization_id=org.id,
        role=UserRole.admin,
    )
    db.add(membership)
    await db.flush()

    return _issue_tokens(db, user)


async def login_user(db: AsyncSession, payload: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account is inactive")

    return _issue_tokens(db, user)


def _issue_tokens(db: AsyncSession, user: User) -> TokenResponse:
    access_token = create_access_token({"sub": user.id})
    refresh_token_str = create_refresh_token({"sub": user.id})

    rt = RefreshToken(
        id=generate_uuid(),
        user_id=user.id,
        token=refresh_token_str,
    )
    db.add(rt)

    return TokenResponse(access_token=access_token, refresh_token=refresh_token_str)


async def refresh_tokens(db: AsyncSession, refresh_token: str) -> TokenResponse:
    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token == refresh_token,
            RefreshToken.is_revoked == False,
        )
    )
    rt = result.scalar_one_or_none()
    if rt is None:
        raise HTTPException(status_code=401, detail="Refresh token revoked or not found")

    # Rotate: revoke old, issue new
    rt.is_revoked = True
    db.add(rt)

    user_result = await db.execute(select(User).where(User.id == payload["sub"]))
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return _issue_tokens(db, user)


async def logout_user(db: AsyncSession, refresh_token: str) -> None:
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token == refresh_token)
    )
    rt = result.scalar_one_or_none()
    if rt:
        rt.is_revoked = True
        db.add(rt)
