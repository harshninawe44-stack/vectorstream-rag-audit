"""API integration tests. Run against PostgreSQL or SQLite test database."""
import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def create_workspace(client, organization, email):
    response = client.post("/api/v1/auth/register", {
        "organization_name": organization,
        "full_name": "Test Admin",
        "email": email,
        "password": "classroom-demo-password",
    }, format="json")
    assert response.status_code == 201, response.data
    return response.data


def test_workspaces_cannot_read_each_others_knowledge_bases():
    first_client = APIClient()
    second_client = APIClient()
    first = create_workspace(first_client, "Tenant One", "one@example.test")
    second = create_workspace(second_client, "Tenant Two", "two@example.test")

    first_client.credentials(HTTP_AUTHORIZATION=f"Bearer {first['access_token']}")
    second_client.credentials(HTTP_AUTHORIZATION=f"Bearer {second['access_token']}")

    created = first_client.post("/api/v1/knowledge-bases", {
        "name": "Private collection",
        "description": "Belongs to tenant one",
    }, format="json")
    assert created.status_code == 201
    knowledge_base_id = created.data["id"]

    other_tenant_list = second_client.get("/api/v1/knowledge-bases")
    assert other_tenant_list.status_code == 200
    assert other_tenant_list.data == []

    cross_tenant_document_access = second_client.get(
        f"/api/v1/knowledge-bases/{knowledge_base_id}/documents"
    )
    assert cross_tenant_document_access.status_code == 404
    assert first["tenant"]["id"] != second["tenant"]["id"]
