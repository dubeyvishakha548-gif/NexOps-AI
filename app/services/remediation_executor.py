from datetime import datetime, timezone


def execute_remediation_dry_run(action: str) -> dict:
    supported_actions = {
        "restart_service",
        "clear_cache",
        "retry_request",
    }

    if action not in supported_actions:
        raise ValueError("Unsupported remediation action")

    return {
        "action": action,
        "execution_status": "simulated",
        "dry_run": True,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "message": (
            f"Dry-run successful for {action}. "
            "No real system changes were performed."
        ),
    }
