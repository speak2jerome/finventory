"""In-process daily backup scheduler.

Uses django-apscheduler so the schedule survives Django auto-reloads
and restarts via a database-backed job store. The schedule itself
(time of day, enabled flag) lives in the ``BackupSchedule`` singleton
and is read on each tick — admins can change the time from the UI and
the next firing picks it up automatically (we re-arm the job after a
schedule update by calling ``reload_schedule``).

Threading model: APScheduler runs a single background thread inside
the Django process. Jobs are persisted to the DB so multi-worker
deployments don't double-fire (django-apscheduler holds a row-level
lock while running).
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

JOB_ID = "dbops:daily_backup"

_scheduler = None  # singleton, set in start_scheduler()


def _run_scheduled_backup() -> None:
    """Job target — runs inside an APScheduler worker thread."""
    from apps.dbops.models import BackupRecord, BackupSchedule
    from apps.dbops.services import BackupError, BackupService

    schedule = BackupSchedule.ensure()
    if not schedule.enabled:
        logger.info("dbops: scheduled backup skipped — schedule is disabled")
        return

    schedule.last_run_at = timezone.now()
    try:
        record = BackupService.create_backup(
            triggered_by=BackupRecord.TRIGGER_SCHEDULED,
            notes="Daily scheduled backup",
        )
        schedule.last_run_status = "success"
        schedule.last_run_error = ""
        logger.info(
            "dbops: scheduled backup succeeded → %s (%d bytes)",
            record.file_name, record.file_size_bytes,
        )
    except BackupError as exc:
        schedule.last_run_status = "failed"
        schedule.last_run_error = str(exc)[:4000]
        logger.exception("dbops: scheduled backup failed")
    finally:
        schedule.save(update_fields=[
            "last_run_at", "last_run_status", "last_run_error", "updated_at",
        ])

    # Best-effort cleanup — never blocks the success of the backup itself.
    try:
        BackupService.cleanup_old_backups()
    except Exception:
        logger.exception("dbops: cleanup_old_backups failed")


def start_scheduler() -> None:
    """Start the scheduler thread once per process.

    Safe to call multiple times: subsequent calls are no-ops.
    """
    global _scheduler
    if _scheduler is not None:
        return

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        from django_apscheduler.jobstores import DjangoJobStore
    except ImportError:
        logger.warning(
            "dbops: django-apscheduler is not installed — daily backup "
            "scheduler will NOT run. Install it via requirements/base.txt."
        )
        return

    scheduler = BackgroundScheduler(timezone=str(settings.TIME_ZONE))
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # Default schedule: 1 AM in the configured timezone. We deliberately
    # do NOT touch the DB at AppConfig.ready() time — Django warns
    # against database access during app initialisation, and the
    # migration table itself may not exist yet on first boot. The job
    # is registered with sensible defaults here; the first time it
    # actually fires, ``BackupSchedule.ensure()`` will be called from
    # the worker thread and create/read the row safely.
    scheduler.add_job(
        _run_scheduled_backup,
        trigger=CronTrigger(hour=1, minute=0),
        id=JOB_ID,
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=60 * 60,  # tolerate 1h delay (e.g. server was down)
    )

    scheduler.start()
    _scheduler = scheduler
    logger.info(
        "dbops: backup scheduler started — default 01:00 %s "
        "(reload_schedule() will pick up admin overrides)",
        settings.TIME_ZONE,
    )

    # Now that the scheduler is running, schedule a one-shot
    # immediate "reload from DB" so the actual configured time takes
    # effect without violating the AppConfig.ready() contract.
    try:
        from apscheduler.triggers.date import DateTrigger
        from datetime import datetime, timedelta
        scheduler.add_job(
            reload_schedule,
            trigger=DateTrigger(run_date=datetime.now() + timedelta(seconds=2)),
            id="dbops:initial_reload",
            replace_existing=True,
        )
    except Exception:
        logger.exception("dbops: failed to schedule initial reload")


def reload_schedule() -> None:
    """Re-read ``BackupSchedule`` from the DB and re-arm the job.

    Called by the admin endpoint after the schedule is updated, so the
    next firing reflects the new time without a Django restart.
    """
    global _scheduler
    if _scheduler is None:
        return

    try:
        from apscheduler.triggers.cron import CronTrigger
        from apps.dbops.models import BackupSchedule
    except ImportError:
        return

    sched_row = BackupSchedule.ensure()
    try:
        _scheduler.reschedule_job(
            JOB_ID,
            trigger=CronTrigger(hour=sched_row.hour, minute=sched_row.minute),
        )
        logger.info(
            "dbops: backup scheduler re-armed for %02d:%02d %s",
            sched_row.hour, sched_row.minute, settings.TIME_ZONE,
        )
    except Exception:
        logger.exception("dbops: failed to re-arm scheduler")
