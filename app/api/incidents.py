from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.incident import Incident
from app.models.user import User

router = APIRouter(prefix="/incidents", tags=["Incident Management"])


@router.get("/")
def list_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incidents = db.scalars(
        select(Incident).order_by(Incident.created_at.desc())
    ).all()

    return {
        "total": len(incidents),
        "incidents": incidents,
    }
