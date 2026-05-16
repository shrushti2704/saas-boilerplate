"""
These tests prove that multi-tenant isolation works correctly.
A user from Org A cannot access data from Org B.
"""
import pytest
from httpx import AsyncClient


async def create_user_and_org(client: AsyncClient, email: str, org: str):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "TestPass123",
            "full_name": "Test User",
            "organization_name": org,
        },
    )
    assert reg.status_code == 201
    return reg.json()["access_token"]


async def create_project(client: AsyncClient, token: str, name: str):
    response = await client.post(
        "/api/v1/projects/",
        json={"name": name, "description": "Test project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_tenant_isolation(client: AsyncClient):
    """
    CRITICAL TEST: Org A's projects must NOT be visible to Org B.
    """
    token_a = await create_user_and_org(client, "alice@acme.com", "Acme Corp")
    token_b = await create_user_and_org(client, "bob@beta.com", "Beta Inc")

    # Org A creates a secret project
    project_a = await create_project(client, token_a, "Acme Secret Project")

    # Org B lists their projects — should see ZERO projects
    response = await client.get(
        "/api/v1/projects/",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 0, "Org B should not see Org A's projects!"

    # Org B tries to access Org A's project by ID — should get 404
    response = await client.get(
        f"/api/v1/projects/{project_a['id']}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response.status_code == 404, "Cross-tenant access must return 404!"


@pytest.mark.asyncio
async def test_project_crud_within_tenant(client: AsyncClient):
    token = await create_user_and_org(client, "charlie@charlie.com", "Charlie Co")

    # Create
    project = await create_project(client, token, "My Project")
    assert project["name"] == "My Project"
    project_id = project["id"]

    # Read
    response = await client.get(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    # Update
    response = await client.put(
        f"/api/v1/projects/{project_id}",
        json={"name": "Updated Project", "status": "completed"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Project"
    assert response.json()["status"] == "completed"

    # Delete
    response = await client.delete(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 204

    # Confirm deleted
    response = await client.get(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404
