from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def _get_required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer") from exc


@dataclass(frozen=True)
class Settings:
    app_env: str
    port: int
    log_level: str
    football_data_base_url: str
    football_data_auth_token: str
    football_data_competition_code: str
    football_data_season: int
    google_calendar_name: str
    google_calendar_id: str
    google_brazil_calendar_name: str
    google_brazil_calendar_id: str
    brazil_team_name: str
    default_timezone: str
    cron_secret: str
    request_timeout_seconds: int
    google_calendar_sync_start: str
    google_calendar_sync_end: str
    event_duration_minutes: int
    google_event_color_id: str
    google_brazil_event_color_id: str

    @classmethod
    def from_env(cls) -> "Settings":
        settings = cls(
            app_env=os.getenv("APP_ENV", "local"),
            port=_get_int("PORT", 8080),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            football_data_base_url=os.getenv(
                "FOOTBALL_DATA_BASE_URL", "https://api.football-data.org/v4"
            ),
            football_data_auth_token=_get_required("FOOTBALL_DATA_AUTH_TOKEN"),
            football_data_competition_code=os.getenv("FOOTBALL_DATA_COMPETITION_CODE", "WC"),
            football_data_season=_get_int("FOOTBALL_DATA_SEASON", 2026),
            google_calendar_name=os.getenv("GOOGLE_CALENDAR_NAME", "Copa do Mundo 2026"),
            google_calendar_id=os.getenv("GOOGLE_CALENDAR_ID", "").strip(),
            google_brazil_calendar_name=os.getenv(
                "GOOGLE_BRAZIL_CALENDAR_NAME", "Brasil na Copa do Mundo 2026"
            ).strip(),
            google_brazil_calendar_id=os.getenv("GOOGLE_BRAZIL_CALENDAR_ID", "").strip(),
            brazil_team_name=os.getenv("BRAZIL_TEAM_NAME", "Brasil").strip(),
            default_timezone=os.getenv("DEFAULT_TIMEZONE", "America/Sao_Paulo"),
            cron_secret=_get_required("CRON_SECRET"),
            request_timeout_seconds=_get_int("REQUEST_TIMEOUT_SECONDS", 20),
            google_calendar_sync_start=os.getenv(
                "GOOGLE_CALENDAR_SYNC_START", "2025-12-01T00:00:00Z"
            ),
            google_calendar_sync_end=os.getenv(
                "GOOGLE_CALENDAR_SYNC_END", "2027-01-01T00:00:00Z"
            ),
            event_duration_minutes=_get_int("EVENT_DURATION_MINUTES", 120),
            google_event_color_id=os.getenv("GOOGLE_EVENT_COLOR_ID", "8").strip(),
            google_brazil_event_color_id=os.getenv("GOOGLE_BRAZIL_EVENT_COLOR_ID", "5").strip(),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.football_data_base_url.startswith("http"):
            raise ValueError("FOOTBALL_DATA_BASE_URL must be a valid HTTP URL")
        if not self.football_data_competition_code:
            raise ValueError("FOOTBALL_DATA_COMPETITION_CODE must not be empty")
        if not self.default_timezone:
            raise ValueError("DEFAULT_TIMEZONE must not be empty")
        if not self.google_calendar_name and not self.google_calendar_id:
            raise ValueError(
                "Either GOOGLE_CALENDAR_NAME or GOOGLE_CALENDAR_ID must be configured"
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
