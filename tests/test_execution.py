from unittest.mock import AsyncMock, patch

from approval_helpers import promote_admin_in_test_db
from test_approvals import (
    create_user_and_login,
    create_incident_and_remediation,
    create_admin,
)


def create_pending_remediation(client):
    operator_headers = create_user_and_login(
        client, "Operator", "operator@example.com", "OperatorPass@123"
    )
    remediation_id = create_incident_and_remediation(
        client, operator_headers
    )
    return operator_headers, remediation_id


def approve_remediation(client, remediation_id):
    admin_headers = create_admin(client)
    response = client.post(
        f"/remediation-approvals/{remediation_id}/approve",
        json={"note": "Approved for execution test"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    return admin_headers


def test_pending_remediation_cannot_execute(client):
    _, remediation_id = create_pending_remediation(client)
    admin_headers = create_admin(client)

    response = client.post(
        f"/remediation-execution/{remediation_id}/execute",
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_approved_remediation_dry_run_executes(client):
    _, remediation_id = create_pending_remediation(client)
    admin_headers = approve_remediation(client, remediation_id)

    response = client.post(
        f"/remediation-execution/{remediation_id}/execute",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "executed"
    assert response.json()["execution"]["dry_run"] is True
    assert response.json()["execution"]["execution_status"] == "simulated"


def test_duplicate_execution_is_blocked(client):
    _, remediation_id = create_pending_remediation(client)
    admin_headers = approve_remediation(client, remediation_id)

    url = f"/remediation-execution/{remediation_id}/execute"

    first = client.post(url, headers=admin_headers)
    second = client.post(url, headers=admin_headers)

    assert first.status_code == 200
    assert second.status_code == 409


def test_non_admin_cannot_execute_remediation(client):
    operator_headers, remediation_id = create_pending_remediation(client)
    approve_remediation(client, remediation_id)

    response = client.post(
        f"/remediation-execution/{remediation_id}/execute",
        headers=operator_headers,
    )

    assert response.status_code == 403
