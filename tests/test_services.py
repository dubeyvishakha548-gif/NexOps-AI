from conftest import TestingSessionLocal
from test_approvals import create_admin
from app.models.organization import Organization


def create_test_organization():
    db = TestingSessionLocal()
    try:
        organization = Organization(
            name="NexOps Test Organization",
            description="Service Registry test organization",
        )
        db.add(organization)
        db.commit()
        db.refresh(organization)
        return organization.id
    finally:
        db.close()


def create_test_service(client, headers, organization_id):
    return client.post(
        "/services/",
        headers=headers,
        json={
            "name": "Test API",
            "service_type": "api",
            "endpoint_url": "https://example.com",
            "environment": "testing",
            "organization_id": organization_id,
        },
    )


def test_admin_can_create_service(client):
    headers = create_admin(client)
    organization_id = create_test_organization()

    response = create_test_service(client, headers, organization_id)

    assert response.status_code == 201
    assert response.json()["service"]["name"] == "Test API"


def test_admin_can_list_services(client):
    headers = create_admin(client)
    organization_id = create_test_organization()
    create_test_service(client, headers, organization_id)

    response = client.get("/services/", headers=headers)

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["services"][0]["name"] == "Test API"


def test_admin_can_update_service(client):
    headers = create_admin(client)
    organization_id = create_test_organization()
    created = create_test_service(client, headers, organization_id)
    service_id = created.json()["service"]["id"]

    response = client.patch(
        f"/services/{service_id}",
        headers=headers,
        json={"name": "Updated Test API"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Test API"


def test_admin_can_delete_service(client):
    headers = create_admin(client)
    organization_id = create_test_organization()
    created = create_test_service(client, headers, organization_id)
    service_id = created.json()["service"]["id"]

    response = client.delete(
        f"/services/{service_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Service deleted successfully"

from unittest.mock import AsyncMock, patch


def test_admin_can_check_registered_service(client):
    headers = create_admin(client)
    organization_id = create_test_organization()
    created = create_test_service(client, headers, organization_id)
    service_id = created.json()["service"]["id"]

    mock_result = {
        "url": "https://example.com",
        "status": "healthy",
        "http_status": 200,
        "response_time_ms": 120.5,
        "error": None,
    }

    with patch(
        "app.services.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = client.post(
            f"/services/{service_id}/check",
            headers=headers,
        )

    assert response.status_code == 200
    assert response.json()["monitoring_result"]["status"] == "healthy"
    assert response.json()["service_id"] == service_id

def test_unhealthy_service_creates_critical_incident(client):
    headers = create_admin(client)
    organization_id = create_test_organization()
    created = create_test_service(client, headers, organization_id)
    service_id = created.json()["service"]["id"]

    mock_result = {
        "url": "https://example.com",
        "status": "unhealthy",
        "http_status": 500,
        "response_time_ms": 250.0,
        "error": None,
    }

    with patch(
        "app.services.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = client.post(
            f"/services/{service_id}/check",
            headers=headers,
        )

    assert response.status_code == 200
    assert response.json()["monitoring_result"]["status"] == "unhealthy"
    assert response.json()["incident"]["severity"] == "critical"
    assert response.json()["incident"]["status"] == "open"
