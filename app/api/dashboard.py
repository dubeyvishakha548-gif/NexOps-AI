from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.models.audit_log import AuditLog
from app.models.incident import Incident
from app.models.monitored_service import MonitoredService
from app.models.monitoring_check import MonitoringCheck
from app.models.remediation import Remediation
from app.models.user import User


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get("/summary")
def dashboard_summary(
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    service_statuses = dict(
        db.query(
            MonitoredService.status,
            func.count(MonitoredService.id),
        ).group_by(MonitoredService.status).all()
    )

    incident_severities = dict(
        db.query(
            Incident.severity,
            func.count(Incident.id),
        ).filter(
            Incident.status == "open"
        ).group_by(Incident.severity).all()
    )

    total_checks = db.query(MonitoringCheck).count()

    healthy_checks = db.query(MonitoringCheck).filter(
        MonitoringCheck.status == "healthy"
    ).count()

    unhealthy_checks = db.query(MonitoringCheck).filter(
        MonitoringCheck.status == "unhealthy"
    ).count()

    average_response_time = db.query(
        func.avg(MonitoringCheck.response_time_ms)
    ).scalar()

    overall_uptime = (
        round((healthy_checks / total_checks) * 100, 2)
        if total_checks else None
    )

    service_metrics = []

    for service in db.query(MonitoredService).all():
        total = db.query(MonitoringCheck).filter(
            MonitoringCheck.service_id == service.id
        ).count()

        healthy = db.query(MonitoringCheck).filter(
            MonitoringCheck.service_id == service.id,
            MonitoringCheck.status == "healthy",
        ).count()

        uptime = round((healthy / total) * 100, 2) if total else None

        avg_response = db.query(
            func.avg(MonitoringCheck.response_time_ms)
        ).filter(
            MonitoringCheck.service_id == service.id
        ).scalar()

        service_metrics.append({
            "service_id": service.id,
            "service_name": service.name,
            "total_checks": total,
            "healthy_checks": healthy,
            "uptime_percentage": uptime,
            "average_response_time_ms": (
                round(avg_response, 2) if avg_response is not None else None
            ),
        })

    return {
        "services": {
            "total": db.query(MonitoredService).count(),
            "healthy": service_statuses.get("healthy", 0),
            "unhealthy": service_statuses.get("unhealthy", 0),
            "unknown": service_statuses.get("unknown", 0),
        },
        "monitoring_metrics": {
            "total_checks": total_checks,
            "healthy_checks": healthy_checks,
            "unhealthy_checks": unhealthy_checks,
            "overall_uptime_percentage": overall_uptime,
            "average_response_time_ms": (
                round(average_response_time, 2)
                if average_response_time is not None else None
            ),
        },
        "service_metrics": service_metrics,
        "incidents": {
            "open": db.query(Incident).filter(
                Incident.status == "open"
            ).count(),
            "critical": incident_severities.get("critical", 0),
            "high": incident_severities.get("high", 0),
            "medium": incident_severities.get("medium", 0),
            "low": incident_severities.get("low", 0),
        },
        "remediations": {
            "pending_approval": db.query(Remediation).filter(
                Remediation.status == "pending_approval"
            ).count(),
        },
        "recent_audit_activity": [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at,
            }
            for log in db.query(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(5).all()
        ],
    }
