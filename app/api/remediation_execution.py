import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.models.remediation import Remediation
from app.models.user import User
from app.services.audit_service import create_audit_log
from app.services.remediation_executor import execute_remediation_dry_run


router = APIRouter(
    prefix="/remediation-execution",
    tags=["Remediation Execution"],
)


@router.post("/{remediation_id}/execute")
def execute_remediation(
    remediation_id: int,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    remediation = db.get(Remediation, remediation_id)

    if remediation is None:
        raise HTTPException(
            status_code=404,
            detail="Remediation not found",
        )

    if remediation.status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Only approved remediation requests can be executed",
        )

    if remediation.executed_at is not None:
        raise HTTPException(
            status_code=409,
            detail="This remediation has already been executed",
        )

    result = execute_remediation_dry_run(remediation.action)

    remediation.status = "executed"
    remediation.execution_result = json.dumps(result)
    remediation.executed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(remediation)

    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="remediation_executed",
        resource_type="remediation",
        resource_id=remediation.id,
        details=result,
    )

    return {
        "message": "Dry-run execution completed",
        "remediation_id": remediation.id,
        "status": remediation.status,
        "execution": result,
        "executed_by": current_user.id,
        "warning": "Simulation only. No real system changes were performed.",
    }
