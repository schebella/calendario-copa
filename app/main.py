from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, Header, HTTPException, status

from app.clients.football_data import FootballDataClient
from app.clients.google_calendar import GoogleCalendarClient
from app.config import get_settings
from app.logging_config import configure_logging
from app.repositories.event_mapping_repository import EventMappingRepository
from app.services.sync_service import SyncService

settings = get_settings()
configure_logging(settings.log_level)
LOGGER = logging.getLogger(__name__)

app = FastAPI(title="World Cup Calendar Sync", version="1.0.0")


def get_sync_service() -> SyncService:
    return SyncService(
        settings=settings,
        api_client=FootballDataClient(settings),
        google_client=GoogleCalendarClient(settings),
        mapping_repository=EventMappingRepository(),
    )


def validate_secret(x_cron_secret: str = Header(default="", alias="X-CRON-SECRET")) -> None:
    if x_cron_secret != settings.cron_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid X-CRON-SECRET"
        )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}


@app.post("/sync", dependencies=[Depends(validate_secret)])
def sync(sync_service: SyncService = Depends(get_sync_service)) -> dict[str, object]:
    result = sync_service.sync()
    response = {
        "fixtures_read": result.fixtures_read,
        "events_created": result.events_created,
        "events_updated": result.events_updated,
        "events_skipped": result.events_skipped,
        "errors": result.errors,
    }
    LOGGER.info("Manual sync completed", extra=response)
    return response
