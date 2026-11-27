from unittest.mock import AsyncMock, patch


def create_operator_and_incident(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "Remediation Tester",
            "email": "remediation@example.com",
            "password": "TestPass@123",
        },
    )

    login = client.post(
        "/auth/login",
        json={
            "email": "remediation@example.com",
            "password": "TestPass@123",
        },
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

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

    incident_id = incident_response.json()["incident"]["id"]
    return headers, incident_id


def test_create_remediation_request(client):
    headers, incident_id = create_operator_and_incident(client)

    response = client.post(
        "/remediations/request",
        json={
            "incident_id": incident_id,
            "action": "restart_service",
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending_approval"
    assert response.json()["requires_human_approval"] is True


def test_reject_invalid_remediation_action(client):
    headers, incident_id = create_operator_and_incident(client)

    response = client.post(
        "/remediations/request",
        json={
            "incident_id": incident_id,
            "action": "delete_database",
        },
        headers=headers,
    )

    assert response.status_code == 400


def test_remediation_requires_existing_incident(client):
    headers, _ = create_operator_and_incident(client)

    response = client.post(
        "/remediations/request",
        json={
            "incident_id": 99999,
            "action": "restart_service",
        },
        headers=headers,
    )

    assert response.status_code == 404
