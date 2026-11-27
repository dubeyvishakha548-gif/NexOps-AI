from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.incident import Incident
from app.models.remediation import Remediation
from app.models.user import User
from app.services.remediation import ALLOWED_ACTIONS


router = APIRouter(prefix="/remediations", tags=["Remediation Approval"])


class RemediationRequest(BaseModel):
    incident_id: int
    action: str = Field(min_length=1, max_length=100)


@router.post("/request", status_code=201)
def request_remediation(
    request: RemediationRequest,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    if request.action not in ALLOWED_ACTIONS:
        raise HTTPException(
            status_code=400,
            detail="Remediation action is not allowed",
        )

    incident = db.get(Incident, request.incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    remediation = Remediation(
        incident_id=incident.id,
        action=request.action,
        status="pending_approval",
        requested_by=current_user.id,
        created_at=datetime.now(timezone.utc),
    )

    db.add(remediation)
    db.commit()
    db.refresh(remediation)

    return {
        "message": "Remediation request submitted for approval",
        "remediation_id": remediation.id,
        "incident_id": remediation.incident_id,
        "action": remediation.action,
        "status": remediation.status,
        "requires_human_approval": True,
    }


@router.get("/")
def list_remediations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = (
        db.query(Remediation)
        .order_by(Remediation.created_at.desc())
        .all()
    )

    return {
        "total": len(records),
        "remediations": [
            {
                "id": item.id,
                "incident_id": item.incident_id,
                "action": item.action,
                "status": item.status,
                "requested_by": item.requested_by,
                "reviewed_by": item.reviewed_by,
                "created_at": item.created_at,
            }
            for item in records
        ],
    }
