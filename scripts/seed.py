"""
Seed script — creates the first superadmin user.
Run: python scripts/seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import select
from app.core.config import settings
from app.core.security import get_password_hash
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User, UserOrganization
from app.db.base import generate_uuid


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    AsyncSession_ = async_sessionmaker(bind=engine, expire_on_commit=False)

    async with AsyncSession_() as db:
        result = await db.execute(
            select(User).where(User.email == settings.FIRST_SUPERADMIN_EMAIL)
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"✅ Superadmin already exists: {settings.FIRST_SUPERADMIN_EMAIL}")
        else:
            superadmin = User(
                id=generate_uuid(),
                email=settings.FIRST_SUPERADMIN_EMAIL,
                hashed_password=get_password_hash(settings.FIRST_SUPERADMIN_PASSWORD),
                full_name="Super Admin",
                is_superadmin=True,
                is_active=True,
            )
            db.add(superadmin)
            await db.commit()
            print(f"🌱 Created superadmin: {settings.FIRST_SUPERADMIN_EMAIL}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())