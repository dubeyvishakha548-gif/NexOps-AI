import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.workers.monitoring_worker import scheduled_monitoring_job

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")


def start_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        scheduled_monitoring_job,
        trigger="interval",
        seconds=60,
        id="automatic_service_monitoring",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    scheduler.start()
    logger.info("NexOps AI monitoring scheduler started.")


def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("NexOps AI monitoring scheduler stopped.")
