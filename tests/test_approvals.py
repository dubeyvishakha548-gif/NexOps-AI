from unittest.mock import AsyncMock, patch

from approval_helpers import promote_admin_in_test_db


def create_user_and_login(client, name, email, password):
    signup = client.post(
        "/auth/signup",
        json={
            "full_name": name,
            "email": email,
            "password": password,
        },
    )
    assert signup.status_code == 201

    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_incident_and_remediation(client, headers):
    mock_result = {
        "url": "https://service.test/",
        "status": "unhealthy",
        "http_status": 500,
        "response_time_ms": 200.0,
        "error": None,
    }

    with patch(
        "app.api.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        incident_response = client.post(
            "/monitoring/check",
            json={"url": "https://service.test/"},
            headers=headers,
        )

    assert incident_response.status_code == 200
    incident_id = incident_response.json()["incident"]["id"]

    response = client.post(
        "/remediations/request",
        json={"incident_id": incident_id, "action": "restart_service"},
        headers=headers,
    )

    assert response.status_code == 201
    return response.json()["remediation_id"]


def create_admin(client):
    create_user_and_login(
        client, "Admin", "admin@example.com", "AdminPass@123"
    )
    promote_admin_in_test_db("admin@example.com")

    login = client.post(
        "/auth/login",
        json={
            "email": "admin@example.com",
            "password": "AdminPass@123",
        },
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_requester_cannot_approve_own_remediation(client):
    operator_headers = create_user_and_login(
        client, "Operator", "operator@example.com", "OperatorPass@123"
    )
    remediation_id = create_incident_and_remediation(client, operator_headers)

    response = client.post(
        f"/remediation-approvals/{remediation_id}/approve",
        json={"note": "Self approval attempt"},
        headers=operator_headers,
    )

    assert response.status_code == 403


def test_admin_can_approve_remediation(client):
    operator_headers = create_user_and_login(
        client, "Operator", "operator@example.com", "OperatorPass@123"
    )
    remediation_id = create_incident_and_remediation(client, operator_headers)
    admin_headers = create_admin(client)

    response = client.post(
        f"/remediation-approvals/{remediation_id}/approve",
        json={"note": "Approved for testing"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_already_reviewed_remediation_cannot_be_approved_again(client):
    operator_headers = create_user_and_login(
        client, "Operator", "operator@example.com", "OperatorPass@123"
    )
    remediation_id = create_incident_and_remediation(client, operator_headers)
    admin_headers = create_admin(client)

    url = f"/remediation-approvals/{remediation_id}/approve"

    first = client.post(url, json={"note": "Approved"}, headers=admin_headers)
    second = client.post(url, json={"note": "Approve again"}, headers=admin_headers)

    assert first.status_code == 200
    assert second.status_code == 409
