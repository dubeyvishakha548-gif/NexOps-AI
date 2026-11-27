from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.monitored_service import MonitoredService
from app.models.monitoring_check import MonitoringCheck
from app.services.monitoring import check_service
from app.services.incident_service import create_incident, resolve_open_incidents


router = APIRouter(prefix="/monitoring", tags=["Service Monitoring"])


class MonitorRequest(BaseModel):
    url: HttpUrl


@router.post("/check")
async def monitor_service(
    request: MonitorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = await check_service(str(request.url))

    service = (
        db.query(MonitoredService)
        .filter(MonitoredService.endpoint_url == str(request.url))
        .first()
    )

    if service:
        service.status = result["status"]

        db.add(
            MonitoringCheck(
                service_id=service.id,
                status=result["status"],
                http_status=result.get("http_status"),
                response_time_ms=result.get("response_time_ms"),
                error_message=result.get("error"),
            )
        )

    incident = None

    if result["status"] == "unhealthy":
        incident = create_incident(db, result)
    else:
        resolve_open_incidents(db, result["url"])
        db.commit()

    return {
        "requested_by": current_user.email,
        "monitoring_result": result,
        "incident": (
            {
                "id": incident.id,
                "title": incident.title,
                "severity": incident.severity,
                "status": incident.status,
            }
            if incident else None
        ),
    }


@router.get("/history/{service_id}")
def get_monitoring_history(
    service_id: int,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = (
        db.query(MonitoredService)
        .filter(MonitoredService.id == service_id)
        .first()
    )

    if service is None:
        raise HTTPException(status_code=404, detail="Service not found")

    checks = (
        db.query(MonitoringCheck)
        .filter(MonitoringCheck.service_id == service_id)
        .order_by(MonitoringCheck.checked_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "service_id": service.id,
        "service_name": service.name,
        "total_records": db.query(MonitoringCheck)
        .filter(MonitoringCheck.service_id == service_id)
        .count(),
        "history": [
            {
                "id": check.id,
                "status": check.status,
                "http_status": check.http_status,
                "response_time_ms": check.response_time_ms,
                "error_message": check.error_message,
                "checked_at": check.checked_at,
            }
            for check in checks
        ],
    }
