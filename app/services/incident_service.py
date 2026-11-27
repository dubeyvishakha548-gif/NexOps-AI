from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.incident import Incident


def create_incident(db: Session, result: dict) -> Incident:
    http_status = result.get("http_status")

    if http_status is not None and http_status >= 500:
        severity = "critical"
    elif http_status is None:
        severity = "high"
    else:
        severity = "medium"

    incident = Incident(
        title=f"Service failure: {result['url']}",
        description="The monitored service returned an unhealthy response.",
        service_url=result["url"],
        severity=severity,
        status="open",
        http_status=http_status,
        response_time_ms=result.get("response_time_ms"),
        error_message=result.get("error"),
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return incident


def resolve_open_incidents(db: Session, service_url: str) -> int:
    incidents = (
        db.query(Incident)
        .filter(
            Incident.service_url == service_url,
            Incident.status == "open",
        )
        .all()
    )

    for incident in incidents:
        incident.status = "resolved"
        incident.resolved_at = datetime.now(timezone.utc)

    if incidents:
        db.commit()

    return len(incidents)
