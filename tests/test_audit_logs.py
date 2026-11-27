from test_approvals import create_user_and_login, create_admin


def test_admin_can_view_audit_logs(client):
    admin_headers = create_admin(client)

    response = client.get("/audit-logs/", headers=admin_headers)

    assert response.status_code == 200
    assert "audit_logs" in response.json()
    assert "total" in response.json()


def test_operator_cannot_view_audit_logs(client):
    operator_headers = create_user_and_login(
        client, "Operator", "operator@example.com", "OperatorPass@123"
    )

    response = client.get("/audit-logs/", headers=operator_headers)

    assert response.status_code == 403


def test_unauthenticated_user_cannot_view_audit_logs(client):
    response = client.get("/audit-logs/")

    assert response.status_code == 401
