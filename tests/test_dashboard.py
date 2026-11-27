from test_approvals import create_user_and_login, create_admin


def test_admin_can_view_dashboard_summary(client):
    headers = create_admin(client)
    response = client.get("/dashboard/summary", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert "services" in data
    assert "incidents" in data
    assert "remediations" in data
    assert "recent_audit_activity" in data


def test_operator_can_view_dashboard_summary(client):
    headers = create_user_and_login(
        client, "Operator", "dashboard_operator@example.com", "OperatorPass@123"
    )
    response = client.get("/dashboard/summary", headers=headers)

    assert response.status_code == 200
    assert "services" in response.json()


def test_unauthenticated_user_cannot_view_dashboard(client):
    response = client.get("/dashboard/summary")

    assert response.status_code == 401
