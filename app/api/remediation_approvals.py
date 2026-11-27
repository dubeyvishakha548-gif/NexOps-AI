from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.models.remediation import Remediation
from app.models.user import User
from app.services.audit_service import create_audit_log


router = APIRouter(
    prefix="/remediation-approvals",
    tags=["Remediation Approval"],
)


class ReviewRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)


def review_remediation(
    remediation_id: int,
    decision: str,
    request: ReviewRequest,
    current_user: User,
    db: Session,
):
    remediation = db.get(Remediation, remediation_id)

    if remediation is None:
        raise HTTPException(status_code=404, detail="Remediation not found")

    if remediation.status != "pending_approval":
        raise HTTPException(
            status_code=409,
            detail="Only pending requests can be reviewed",
        )

    if remediation.requested_by == current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot review your own remediation request",
        )

    remediation.status = decision
    remediation.reviewed_by = current_user.id
    remediation.review_note = request.note
    remediation.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(remediation)

    create_audit_log(
        db=db,
        user_id=current_user.id,
        action=f"remediation_{decision}",
        resource_type="remediation",
        resource_id=remediation.id,
        details={"review_note": request.note},
    )

    return {
        "message": f"Remediation request {decision}",
        "remediation_id": remediation.id,
        "status": remediation.status,
        "reviewed_by": remediation.reviewed_by,
        "review_note": remediation.review_note,
    }


@router.post("/{remediation_id}/approve")
def approve_remediation(
    remediation_id: int,
    request: ReviewRequest,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return review_remediation(
        remediation_id, "approved", request, current_user, db
    )


@router.post("/{remediation_id}/reject")
def reject_remediation(
    remediation_id: int,
    request: ReviewRequest,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return review_remediation(
        remediation_id, "rejected", request, current_user, db
    )
