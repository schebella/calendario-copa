from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Callable

from app.clients.football_data import FootballDataClient
from app.clients.google_calendar import GoogleCalendarClient
from app.config import Settings
from app.data.brazil_projection_fixtures import build_brazil_projection_fixtures
from app.models.fixture_models import FixtureScore, FixtureVenue, NormalizedFixture, Participant
from app.repositories.event_mapping_repository import EventMappingRepository
from app.services.formatter import (
    build_event_description,
    build_event_title,
    build_projected_event_description,
    build_projected_event_title,
)
from app.services.team_flags import resolve_team_presentation
from app.services.timezone_utils import convert_timezone, parse_api_datetime

LOGGER = logging.getLogger(__name__)

API_STATUS_MAP = {
    "SCHEDULED": "scheduled",
    "TIMED": "scheduled",
    "IN_PLAY": "live",
    "PAUSED": "live",
    "FINISHED": "finished",
    "POSTPONED": "postponed",
    "SUSPENDED": "postponed",
    "CANCELLED": "cancelled",
    "AWARDED": "finished",
}


@dataclass
class SyncResult:
    fixtures_read: int = 0
    events_created: int = 0
    events_updated: int = 0
    events_skipped: int = 0
    errors: list[str] = field(default_factory=list)
    target: str = "all"


class SyncService:
    def __init__(
        self,
        settings: Settings,
        api_client: FootballDataClient,
        google_client: GoogleCalendarClient,
        mapping_repository: EventMappingRepository,
    ):
        self.settings = settings
        self.api_client = api_client
        self.google_client = google_client
        self.mapping_repository = mapping_repository

    def sync(self) -> SyncResult:
        fetch_errors: list[str] = []
        try:
            fixtures = self.api_client.fetch_world_cup_fixtures()
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("Fixture fetch failed")
            fixtures = []
            fetch_errors.append(f"football-data fixtures: {exc}")
        main_result = self._sync_calendar(
            fixtures=fixtures,
            calendar_id=self.settings.google_calendar_id,
            calendar_name=self.settings.google_calendar_name,
            target="all",
            color_id=self.settings.google_event_color_id,
        )
        brazil_result = self._sync_calendar(
            fixtures=fixtures,
            calendar_id=self.settings.google_brazil_calendar_id,
            calendar_name=self.settings.google_brazil_calendar_name,
            target="brazil",
            fixture_filter=self._is_brazil_fixture,
            color_id=self.settings.google_brazil_event_color_id,
            extra_fixtures=build_brazil_projection_fixtures(self.settings.default_timezone),
        )
        return SyncResult(
            fixtures_read=main_result.fixtures_read,
            events_created=main_result.events_created + brazil_result.events_created,
            events_updated=main_result.events_updated + brazil_result.events_updated,
            events_skipped=main_result.events_skipped + brazil_result.events_skipped,
            errors=fetch_errors + main_result.errors + brazil_result.errors,
            target="combined",
        )

    def _sync_calendar(
        self,
        fixtures: list[dict[str, Any]],
        calendar_id: str,
        calendar_name: str,
        target: str,
        fixture_filter: Callable[[dict[str, Any]], bool] | None = None,
        color_id: str = "",
        extra_fixtures: list[NormalizedFixture] | None = None,
    ) -> SyncResult:
        result = SyncResult(target=target)
        ensured_calendar_id = self.google_client.ensure_calendar(calendar_id, calendar_name)
        filtered_fixtures = (
            [fixture for fixture in fixtures if fixture_filter(fixture)]
            if fixture_filter
            else fixtures
        )
        result.fixtures_read = len(filtered_fixtures)
        existing_map = self.mapping_repository.build_fixture_map(
            self.google_client.list_relevant_events(ensured_calendar_id)
        )
        promoted_projection_ids: set[str] = set()

        for raw_fixture in filtered_fixtures:
            try:
                fixture = self.normalize_fixture(raw_fixture)
                self._upsert_fixture(
                    ensured_calendar_id,
                    fixture,
                    existing_map,
                    color_id,
                    result,
                    projection_candidates=extra_fixtures or [],
                    promoted_projection_ids=promoted_projection_ids,
                )
            except Exception as exc:  # noqa: BLE001
                fixture_id = raw_fixture.get("id", "unknown")
                message = f"{target} fixture {fixture_id}: {exc}"
                LOGGER.exception("Sync error", extra={"fixture_id": fixture_id, "target": target})
                result.errors.append(message)

        for fixture in extra_fixtures or []:
            if fixture.fixture_id in promoted_projection_ids:
                continue
            try:
                self._upsert_fixture(ensured_calendar_id, fixture, existing_map, color_id, result)
                result.fixtures_read += 1
            except Exception as exc:  # noqa: BLE001
                message = f"{target} fixture {fixture.fixture_id}: {exc}"
                LOGGER.exception(
                    "Sync error", extra={"fixture_id": fixture.fixture_id, "target": target}
                )
                result.errors.append(message)
        LOGGER.info(
            "Sync completed",
            extra={
                "target": result.target,
                "fixtures_read": result.fixtures_read,
                "events_created": result.events_created,
                "events_updated": result.events_updated,
                "events_skipped": result.events_skipped,
                "errors": len(result.errors),
            },
        )
        return result

    def _upsert_fixture(
        self,
        calendar_id: str,
        fixture: NormalizedFixture,
        existing_map: dict[str, Any],
        color_id: str,
        result: SyncResult,
        projection_candidates: list[NormalizedFixture] | None = None,
        promoted_projection_ids: set[str] | None = None,
    ) -> None:
        signature = fixture.signature()
        existing = existing_map.get(fixture.fixture_id)
        if existing is None:
            projected_match = self._find_matching_projection(
                fixture, existing_map, projection_candidates or []
            )
            if projected_match is not None:
                existing = existing_map.pop(projected_match.fixture_id)
                if promoted_projection_ids is not None:
                    promoted_projection_ids.add(projected_match.fixture_id)
        event_body = self._build_event_body(fixture, signature, color_id=color_id)
        if existing is None:
            created_event = self.google_client.create_event(calendar_id, event_body)
            if created_event.get("id"):
                existing_map.update(self.mapping_repository.build_fixture_map([created_event]))
            result.events_created += 1
            return
        if self._event_matches(existing.raw_event, event_body, signature):
            result.events_skipped += 1
            return
        updated_event = self.google_client.update_event(calendar_id, existing.event_id, event_body)
        if updated_event.get("id"):
            existing_map.update(self.mapping_repository.build_fixture_map([updated_event]))
        result.events_updated += 1

    @staticmethod
    def _find_matching_projection(
        fixture: NormalizedFixture,
        existing_map: dict[str, Any],
        projection_candidates: list[NormalizedFixture],
    ) -> NormalizedFixture | None:
        if "projection" in fixture.raw_payload:
            return None
        for candidate in projection_candidates:
            if candidate.fixture_id not in existing_map:
                continue
            if (
                candidate.round_name == fixture.round_name
                and candidate.kickoff_local == fixture.kickoff_local
            ):
                return candidate
        return None

    def normalize_fixture(self, raw_fixture: dict[str, Any]) -> NormalizedFixture:
        home = self._extract_participant(raw_fixture.get("homeTeam"))
        away = self._extract_participant(raw_fixture.get("awayTeam"))
        kickoff_utc = parse_api_datetime(raw_fixture["utcDate"])
        local_kickoff = convert_timezone(kickoff_utc, self.settings.default_timezone)
        score = raw_fixture.get("score") or {}
        full_time = score.get("fullTime") or {}
        stage = raw_fixture.get("stage")
        group = raw_fixture.get("group")
        round_name = self._build_round_name(stage, group)
        area = raw_fixture.get("area") or {}
        competition = raw_fixture.get("competition") or {}
        return NormalizedFixture(
            fixture_id=str(raw_fixture["id"]),
            kickoff_utc=kickoff_utc,
            kickoff_local=local_kickoff,
            original_timezone="UTC",
            round_name=round_name,
            status=self._normalize_status(raw_fixture.get("status")),
            status_long=raw_fixture.get("status", "Status não informado"),
            home=home,
            away=away,
            score=FixtureScore(home=full_time.get("home"), away=full_time.get("away")),
            venue=FixtureVenue(
                stadium=raw_fixture.get("venue") or "",
                city="",
                country=area.get("name") or competition.get("name") or "",
            ),
            source_link=(
                "https://www.football-data.org/documentation/quickstart"
            ),
            raw_payload=raw_fixture,
        )

    def _build_event_body(
        self, fixture: NormalizedFixture, signature: str, color_id: str = ""
    ) -> dict[str, Any]:
        is_projection = "projection" in fixture.raw_payload
        body = {
            "summary": (
                build_projected_event_title(fixture) if is_projection else build_event_title(fixture)
            ),
            "description": (
                build_projected_event_description(fixture)
                if is_projection
                else build_event_description(fixture)
            ),
            "start": {
                "dateTime": fixture.kickoff_local.isoformat(),
                "timeZone": self.settings.default_timezone,
            },
            "end": {
                "dateTime": (
                    fixture.kickoff_local
                    + timedelta(minutes=self.settings.event_duration_minutes)
                ).isoformat(),
                "timeZone": self.settings.default_timezone,
            },
            "location": self._build_location(fixture),
            "extendedProperties": {
                "private": {
                    "fixture_id": fixture.fixture_id,
                    "signature": signature,
                    "status": fixture.status,
                }
            },
        }
        target_color_id = color_id or self.settings.google_event_color_id
        if target_color_id:
            body["colorId"] = target_color_id
        return body

    def _is_brazil_fixture(self, raw_fixture: dict[str, Any]) -> bool:
        target = self.settings.brazil_team_name.casefold()
        accepted = {target, "brazil", "brasil", "bra"}
        candidates = [
            ((raw_fixture.get("homeTeam") or {}).get("name") or "").strip(),
            ((raw_fixture.get("homeTeam") or {}).get("shortName") or "").strip(),
            ((raw_fixture.get("homeTeam") or {}).get("tla") or "").strip(),
            ((raw_fixture.get("awayTeam") or {}).get("name") or "").strip(),
            ((raw_fixture.get("awayTeam") or {}).get("shortName") or "").strip(),
            ((raw_fixture.get("awayTeam") or {}).get("tla") or "").strip(),
        ]
        return any(candidate.casefold() in accepted for candidate in candidates if candidate)

    @staticmethod
    def _build_location(fixture: NormalizedFixture) -> str:
        country = fixture.venue.country
        if country.strip().lower() == "world":
            country = ""
        parts = [fixture.venue.stadium, fixture.venue.city, country]
        return ", ".join(part for part in parts if part)

    @staticmethod
    def _event_matches(
        existing_event: dict[str, Any], event_body: dict[str, Any], signature: str
    ) -> bool:
        existing_signature = (
            existing_event.get("extendedProperties", {}).get("private", {}).get("signature")
        )
        return (
            existing_signature == signature
            and existing_event.get("summary") == event_body.get("summary")
            and existing_event.get("description") == event_body.get("description")
            and existing_event.get("location", "") == event_body.get("location", "")
            and existing_event.get("colorId") == event_body.get("colorId")
        )

    @staticmethod
    def _normalize_status(status: str | None) -> str:
        if not status:
            return "scheduled"
        return API_STATUS_MAP.get(status.upper(), "scheduled")

    @staticmethod
    def _extract_participant(team_data: dict[str, Any] | None) -> Participant:
        if not team_data:
            return Participant(name="A definir", flag="", code="", is_placeholder=True)
        presentation = resolve_team_presentation(
            name=(team_data.get("name") or "").strip() or None,
            tla=(team_data.get("tla") or "").strip() or None,
            fallback_name=(team_data.get("shortName") or "").strip() or None,
        )
        return Participant(
            name=presentation.name,
            flag=presentation.flag,
            code=presentation.code,
            is_placeholder=SyncService._is_placeholder(presentation.name),
        )

    @staticmethod
    def _build_round_name(stage: str | None, group: str | None) -> str:
        stage_label = SyncService._format_round_part(stage)
        group_label = SyncService._format_round_part(group)
        if stage_label and group_label:
            return f"{stage_label} - {group_label}"
        if stage_label:
            return stage_label
        if group_label:
            return group_label
        return "Fase não informada"

    @staticmethod
    def _format_round_part(value: str | None) -> str:
        if not value:
            return ""
        mapping = {
            "GROUP_STAGE": "Fase de Grupos",
            "GROUP": "Grupo",
            "LAST_64": "32 Avos",
            "LAST_32": "16 Avos",
            "LAST_16": "Oitavas de Final",
            "QUARTER_FINALS": "Quartas de Final",
            "SEMI_FINALS": "Semifinais",
            "THIRD_PLACE": "3º e 4º Lugar",
            "FINAL": "Final",
        }
        if value in mapping:
            return mapping[value]
        if value.startswith("GROUP_") and len(value) == 7:
            return f"Grupo {value[-1]}"
        return value.replace("_", " ").title()

    @staticmethod
    def _is_placeholder(name: str) -> bool:
        lowered = name.lower()
        return lowered in {"a definir", "tbd", "to be determined"} or any(
            marker in lowered for marker in ["grupo", "winner", "runner-up", "3rd", "seed", "?"]
        )
