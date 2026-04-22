from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo


def parse_api_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def convert_timezone(dt: datetime, timezone_name: str) -> datetime:
    return dt.astimezone(ZoneInfo(timezone_name))
