from datetime import datetime, timezone


ALLOWED_ACTIONS = {
    "restart_service",
    "clear_cache",
    "retry_request",
}


def create_remediation_plan(
    incident_id: int,
    action: str,
) -> dict:
    if action not in ALLOWED_ACTIONS:
        raise ValueError("Remediation action is not allowed")

    return {
        "incident_id": incident_id,
        "action": action,
        "status": "pending_approval",
        "requires_human_approval": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "message": "Action is waiting for human approval.",
    }
