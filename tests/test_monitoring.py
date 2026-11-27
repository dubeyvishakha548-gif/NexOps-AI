from unittest.mock import AsyncMock, patch


def get_auth_headers(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "Monitor Tester",
            "email": "monitor@example.com",
            "password": "TestPass@123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "monitor@example.com",
            "password": "TestPass@123",
        },
    )

    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_monitor_healthy_service(client):
    headers = get_auth_headers(client)

    mock_result = {
        "url": "https://service.test/",
        "status": "healthy",
        "http_status": 200,
        "response_time_ms": 120.5,
        "error": None,
    }

    with patch(
        "app.api.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = client.post(
            "/monitoring/check",
            json={"url": "https://service.test/"},
            headers=headers,
        )

    assert response.status_code == 200
    assert response.json()["monitoring_result"]["status"] == "healthy"
    assert response.json()["incident"] is None


def test_monitor_failed_service_creates_incident(client):
    headers = get_auth_headers(client)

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
        response = client.post(
            "/monitoring/check",
            json={"url": "https://service.test/"},
            headers=headers,
        )

    assert response.status_code == 200
    assert response.json()["incident"]["severity"] == "critical"
    assert response.json()["incident"]["status"] == "open"


def test_monitoring_requires_authentication(client):
    response = client.post(
        "/monitoring/check",
        json={"url": "https://service.test/"},
    )

    assert response.status_code == 401


def test_monitoring_resolves_incident_when_service_recovers(client):
    headers = get_auth_headers(client)

    unhealthy_result = {
        "url": "https://service.test/",
        "status": "unhealthy",
        "http_status": 500,
        "response_time_ms": 200.0,
        "error": None,
    }

    healthy_result = {
        "url": "https://service.test/",
        "status": "healthy",
        "http_status": 200,
        "response_time_ms": 120.5,
        "error": None,
    }

    with patch(
        "app.api.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=unhealthy_result,
    ):
        failed_response = client.post(
            "/monitoring/check",
            json={"url": "https://service.test/"},
            headers=headers,
        )

    assert failed_response.status_code == 200
    assert failed_response.json()["incident"]["status"] == "open"

    with patch(
        "app.api.monitoring.check_service",
        new_callable=AsyncMock,
        return_value=healthy_result,
    ):
        recovered_response = client.post(
            "/monitoring/check",
            json={"url": "https://service.test/"},
            headers=headers,
        )

    assert recovered_response.status_code == 200
    assert recovered_response.json()["incident"] is None

    incidents_response = client.get("/incidents/", headers=headers)
    assert incidents_response.status_code == 200

    incidents = incidents_response.json()["incidents"]
    assert len(incidents) == 1
    assert incidents[0]["status"] == "resolved"
    assert incidents[0]["resolved_at"] is not None
