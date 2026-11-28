from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.organization import Organization
from app.models.user import User
from app.workers.scheduler import start_scheduler, shutdown_scheduler

from app.api.auth import router as auth_router
from app.api.monitoring import router as monitoring_router
from app.api.incidents import router as incidents_router
from app.api.ai import router as ai_router
from app.api.remediations import router as remediations_router
from app.api.remediation_approvals import router as remediation_approvals_router
from app.api.remediation_execution import router as remediation_execution_router
from app.api.audit_logs import router as audit_logs_router
from app.api.dashboard import router as dashboard_router
from app.api.services import router as services_router
from app.api.knowledge import router as knowledge_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        organization = db.query(Organization).filter(
            Organization.name == "NexOps Demo Organization"
        ).first()
        if organization is None:
            db.add(Organization(name="NexOps Demo Organization"))
            db.commit()

        if settings.ADMIN_EMAIL:
            admin_user = db.query(User).filter(
                User.email == settings.ADMIN_EMAIL
            ).first()
            if admin_user and admin_user.role != "admin":
                admin_user.role = "admin"
                db.commit()
    finally:
        db.close()

    if settings.ENABLE_SCHEDULER:
        start_scheduler()
    try:
        yield
    finally:
        if settings.ENABLE_SCHEDULER:
            shutdown_scheduler()


app = FastAPI(
    title="NexOps AI",
    description="AI-Powered Intelligent IT Operations Platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(',') if origin.strip()], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])

app.include_router(auth_router)
app.include_router(monitoring_router)
app.include_router(incidents_router)
app.include_router(ai_router)
app.include_router(remediations_router)
app.include_router(remediation_approvals_router)
app.include_router(remediation_execution_router)
app.include_router(audit_logs_router)
app.include_router(dashboard_router)
app.include_router(services_router)
app.include_router(knowledge_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to NexOps AI",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NexOps AI",
    }
