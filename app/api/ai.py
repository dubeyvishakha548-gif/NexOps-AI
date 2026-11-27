from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.incident import Incident
from app.models.user import User
from app.services.ai_engine import analyze_incident
from app.services.knowledge_retrieval import retrieve_relevant_articles

router = APIRouter(prefix="/ai", tags=["AI Root Cause Analysis"])


@router.get("/analyze/{incident_id}")
def analyze_incident_api(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.get(Incident, incident_id)

    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    knowledge_articles = retrieve_relevant_articles(db, incident)

    return analyze_incident(
        incident,
        knowledge_articles=knowledge_articles,
    )
