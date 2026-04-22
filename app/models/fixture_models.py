from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Participant:
    name: str
    flag: str
    code: str
    is_placeholder: bool


@dataclass(frozen=True)
class FixtureScore:
    home: int | None
    away: int | None


@dataclass(frozen=True)
class FixtureVenue:
    stadium: str
    city: str
    country: str


@dataclass(frozen=True)
class NormalizedFixture:
    fixture_id: str
    kickoff_utc: datetime
    kickoff_local: datetime
    original_timezone: str
    round_name: str
    status: str
    status_long: str
    home: Participant
    away: Participant
    score: FixtureScore
    venue: FixtureVenue
    source_link: str
    raw_payload: dict[str, Any]

    def canonical_payload(self) -> dict[str, Any]:
        return {
            "fixture_id": self.fixture_id,
            "kickoff_utc": self.kickoff_utc.isoformat(),
            "kickoff_local": self.kickoff_local.isoformat(),
            "original_timezone": self.original_timezone,
            "round_name": self.round_name,
            "status": self.status,
            "status_long": self.status_long,
            "home_name": self.home.name,
            "home_flag": self.home.flag,
            "home_code": self.home.code,
            "home_placeholder": self.home.is_placeholder,
            "away_name": self.away.name,
            "away_flag": self.away.flag,
            "away_code": self.away.code,
            "away_placeholder": self.away.is_placeholder,
            "score_home": self.score.home,
            "score_away": self.score.away,
            "stadium": self.venue.stadium,
            "city": self.venue.city,
            "country": self.venue.country,
            "source_link": self.source_link,
        }

    def signature(self) -> str:
        serialized = json.dumps(
            self.canonical_payload(), ensure_ascii=True, sort_keys=True, separators=(",", ":")
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
