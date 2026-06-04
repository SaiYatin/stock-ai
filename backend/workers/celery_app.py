"""
Celery application instance for stock-ai background workers.

Start a worker::

    celery -A backend.workers.celery_app worker --loglevel=info

Start the beat scheduler::

    celery -A backend.workers.celery_app beat --loglevel=info
"""

from __future__ import annotations

import os

from celery import Celery
from celery.schedules import crontab

from backend.config import get_settings

os.environ.setdefault("CELERY_CONFIG_MODULE", "backend.config")

settings = get_settings()

celery_app = Celery("stockai")

celery_app.config_from_object(
    {
        # Broker & result backend (Redis)
        "broker_url": settings.celery_broker_url,
        "result_backend": settings.celery_result_backend,
        # Serialization
        "task_serializer": "json",
        "result_serializer": "json",
        "accept_content": ["json"],
        # Timezone
        "timezone": settings.market_timezone,
        "enable_utc": True,
        # Task discovery
        "imports": ["backend.workers.tasks"],
        # Reliability
        "task_acks_late": True,
        "worker_prefetch_multiplier": 1,
        "task_reject_on_worker_lost": True,
        # Result expiry (24 h)
        "result_expires": 86400,
    }
)

# ---------------------------------------------------------------------------
# Celery Beat — periodic task schedule
# ---------------------------------------------------------------------------

celery_app.conf.beat_schedule = {
    "refresh-market-data": {
        "task": "backend.workers.tasks.task_ingest_market_data",
        "schedule": 1800.0,  # Every 30 minutes
        "options": {"queue": "default"},
    },
    "recompute-analytics": {
        "task": "backend.workers.tasks.task_recompute_portfolio",
        "schedule": 3600.0,  # Every hour
        "options": {"queue": "default"},
    },
    "daily-recommendations": {
        "task": "backend.workers.tasks.task_recompute_recommendations",
        "schedule": crontab(hour=16, minute=0),  # 4 PM IST (after market close)
        "options": {"queue": "default"},
    },
}
