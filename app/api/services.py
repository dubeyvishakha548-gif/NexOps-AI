from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.models.monitored_service import MonitoredService
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.user import User


router = APIRouter(prefix="/services", tags=["Service Registry"])


class ServiceCreate(BaseModel):
    name: str
    service_type: str = "api"
    endpoint_url: HttpUrl
    environment: str = "development"
    organization_id: int


class ServiceUpdate(BaseModel):
    name: str | None = None
    service_type: str | None = None
    endpoint_url: HttpUrl | None = None
    environment: str | None = None


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_service(
    request: ServiceCreate,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    organization = db.query(Organization).filter(
        Organization.id == request.organization_id
    ).first()

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    service = MonitoredService(
        name=request.name,
        service_type=request.service_type,
        endpoint_url=str(request.endpoint_url),
        environment=request.environment,
        organization_id=request.organization_id,
    )

    db.add(service)
    db.commit()
    db.refresh(service)
    audit_log = AuditLog(
        user_id=current_user.id,
        action="SERVICE_CREATED",
        resource_type="service",
        resource_id=service.id,
        details={"name": service.name, "endpoint_url": service.endpoint_url},
    )
    db.add(audit_log)
    db.commit()

    return {
        "message": "Service registered successfully",
        "service": {
            "id": service.id,
            "name": service.name,
            "service_type": service.service_type,
            "endpoint_url": service.endpoint_url,
            "environment": service.environment,
            "status": service.status,
            "organization_id": service.organization_id,
        },
    }


@router.get("/")
def list_services(
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    services = db.query(MonitoredService).order_by(
        MonitoredService.id.desc()
    ).all()

    return {
        "total": len(services),
        "services": [
            {
                "id": service.id,
                "name": service.name,
                "service_type": service.service_type,
                "endpoint_url": service.endpoint_url,
                "environment": service.environment,
                "status": service.status,
                "organization_id": service.organization_id,
            }
            for service in services
        ],
    }

@router.patch("/{service_id}")
def update_service(
    service_id: int,
    request: ServiceUpdate,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    service = db.query(MonitoredService).filter(
        MonitoredService.id == service_id
    ).first()

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    for field, value in request.model_dump(exclude_unset=True, exclude_none=True).items():
        if field == "endpoint_url":
            value = str(value)
        setattr(service, field, value)

    db.commit()
    db.refresh(service)
    audit_log = AuditLog(
        user_id=current_user.id,
        action="SERVICE_UPDATED",
        resource_type="service",
        resource_id=service.id,
        details={"name": service.name, "endpoint_url": service.endpoint_url},
    )
    db.add(audit_log)
    db.commit()

    return {
        "message": "Service updated successfully",
        "service_id": service.id,
        "name": service.name,
        "endpoint_url": service.endpoint_url,
    }


@router.delete("/{service_id}")
def delete_service(
    service_id: int,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    service = db.query(MonitoredService).filter(
        MonitoredService.id == service_id
    ).first()

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")


    audit_log = AuditLog(
        user_id=current_user.id,
        action="SERVICE_DELETED",
        resource_type="service",
        resource_id=service.id,
        details={"name": service.name, "endpoint_url": service.endpoint_url},
    )
    db.add(audit_log)
    db.delete(service)
    db.commit()

    return {"message": "Service deleted successfully"}

@router.post("/{service_id}/check")
async def check_registered_service(
    service_id: int,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    from app.services.monitoring import check_service
    from app.services.incident_service import create_incident, resolve_open_incidents

    service = db.query(MonitoredService).filter(
        MonitoredService.id == service_id
    ).first()

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    result = await check_service(service.endpoint_url)

    service.status = result["status"]
    db.commit()
    db.refresh(service)

    incident = None

    if result["status"] == "unhealthy":
        incident = create_incident(db, result)
    else:
        resolve_open_incidents(db, result["url"])

    return {
        "service_id": service.id,
        "service_name": service.name,
        "monitoring_result": result,
        "incident": (
            {
                "id": incident.id,
                "severity": incident.severity,
                "status": incident.status,
            }
            if incident else None
        ),
    }





