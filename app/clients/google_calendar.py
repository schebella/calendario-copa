from __future__ import annotations

import logging
from typing import Any

from google.auth import default
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import Settings

LOGGER = logging.getLogger(__name__)


class GoogleCalendarClient:
    def __init__(self, settings: Settings):
        credentials, _ = default(scopes=["https://www.googleapis.com/auth/calendar"])
        self.settings = settings
        self.service = build("calendar", "v3", credentials=credentials, cache_discovery=False)

    def ensure_calendar(self, calendar_id: str = "", calendar_name: str = "") -> str:
        target_calendar_id = calendar_id or self.settings.google_calendar_id
        target_calendar_name = calendar_name or self.settings.google_calendar_name
        if target_calendar_id:
            return target_calendar_id
        page_token = None
        while True:
            response = self.service.calendarList().list(pageToken=page_token).execute()
            for item in response.get("items", []):
                if item.get("summary") == target_calendar_name:
                    return item["id"]
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        created = (
            self.service.calendars()
            .insert(body={"summary": target_calendar_name})
            .execute()
        )
        LOGGER.info("Calendar created", extra={"calendar_id": created["id"]})
        return created["id"]

    def list_relevant_events(self, calendar_id: str) -> list[dict[str, Any]]:
        page_token = None
        events: list[dict[str, Any]] = []
        while True:
            response = (
                self.service.events()
                .list(
                    calendarId=calendar_id,
                    timeMin=self.settings.google_calendar_sync_start,
                    timeMax=self.settings.google_calendar_sync_end,
                    singleEvents=False,
                    maxResults=2500,
                    pageToken=page_token,
                )
                .execute()
            )
            events.extend(response.get("items", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return events

    def create_event(self, calendar_id: str, event_body: dict[str, Any]) -> dict[str, Any]:
        return self.service.events().insert(calendarId=calendar_id, body=event_body).execute()

    def update_event(
        self, calendar_id: str, event_id: str, event_body: dict[str, Any]
    ) -> dict[str, Any]:
        return (
            self.service.events()
            .patch(calendarId=calendar_id, eventId=event_id, body=event_body)
            .execute()
        )

    @staticmethod
    def is_permission_error(error: Exception) -> bool:
        return isinstance(error, HttpError) and error.resp.status in {403, 404}
