import asyncio
import logging

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.monitored_service import MonitoredService
from app.models.incident import Incident
from app.models.monitoring_check import MonitoringCheck
from app.services.monitoring import check_service
from app.services.incident_service import create_incident, resolve_open_incidents

logger = logging.getLogger(__name__)


async def check_all_services(services):
    return await asyncio.gather(
        *(check_service(service.endpoint_url) for service in services),
        return_exceptions=True,
    )


def run_monitoring_cycle(db: Session):
    services = db.query(MonitoredService).all()

    if not services:
        logger.info("No registered services found.")
        return {"checked": 0, "healthy": 0, "unhealthy": 0, "errors": 0}

    results = asyncio.run(check_all_services(services))

    summary = {
        "checked": len(services),
        "healthy": 0,
        "unhealthy": 0,
        "errors": 0,
    }

    for service, result in zip(services, results):

        if isinstance(result, Exception):
            logger.error(
                "Monitoring failed for service %s: %s",
                service.name,
                result,
            )

            service.status = "unknown"

            db.add(
                MonitoringCheck(
                    service_id=service.id,
                    status="error",
                    error_message=str(result),
                )
            )

            summary["errors"] += 1
            continue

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

        if result["status"] == "healthy":
            resolve_open_incidents(db, result["url"])
            summary["healthy"] += 1
            continue

        summary["unhealthy"] += 1

        existing_incident = (
            db.query(Incident)
            .filter(
                Incident.service_url == result["url"],
                Incident.status == "open",
            )
            .first()
        )

        if existing_incident is None:
            create_incident(db, result)

    db.commit()

    logger.info("Monitoring cycle completed: %s", summary)

    return summary


def scheduled_monitoring_job():
    db = SessionLocal()

    try:
        return run_monitoring_cycle(db)
    except Exception:
        db.rollback()
        logger.exception("Scheduled monitoring cycle failed.")
    finally:
        db.close()
