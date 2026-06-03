from datetime import datetime, timezone

from app.data.brazil_projection_fixtures import build_brazil_projection_fixtures
from app.models.fixture_models import FixtureScore, FixtureVenue, NormalizedFixture, Participant
from app.repositories.event_mapping_repository import EventMappingRepository
from app.services.sync_service import SyncService


class FakeApiClient:
    def __init__(self, fixtures):
        self.fixtures = fixtures

    def fetch_world_cup_fixtures(self):
        return self.fixtures


class FailingApiClient:
    def fetch_world_cup_fixtures(self):
        raise RuntimeError("football-data down")


class FakeGoogleClient:
    def __init__(self, existing_events=None):
        self.existing_events = existing_events or []
        self.created = []
        self.updated = []

    def ensure_calendar(self, calendar_id="", calendar_name=""):
        return calendar_id or calendar_name or "calendar-1"

    def list_relevant_events(self, calendar_id):
        return self.existing_events

    def create_event(self, calendar_id, event_body):
        self.created.append(event_body)
        return event_body

    def update_event(self, calendar_id, event_id, event_body):
        self.updated.append((event_id, event_body))
        return event_body


class FakeSettings:
    default_timezone = "America/Sao_Paulo"
    event_duration_minutes = 120
    google_event_color_id = "8"
    google_brazil_event_color_id = "5"
    google_calendar_id = "calendar-all"
    google_calendar_name = "Copa do Mundo 2026"
    google_brazil_calendar_id = "calendar-brasil"
    google_brazil_calendar_name = "Brasil na Copa do Mundo 2026"
    brazil_team_name = "Brasil"


def _raw_fixture():
    return {
        "area": {"name": "World"},
        "competition": {"name": "FIFA World Cup", "code": "WC"},
        "id": 123,
        "utcDate": "2026-06-11T18:00:00Z",
        "status": "TIMED",
        "stage": "GROUP_STAGE",
        "group": "GROUP_A",
        "venue": "Estadio Azteca",
        "homeTeam": {
            "name": "Brazil",
            "shortName": "Brasil",
            "tla": "BRA",
        },
        "awayTeam": {
            "name": "France",
            "shortName": "France",
            "tla": "FRA",
        },
        "score": {"fullTime": {"home": None, "away": None}},
    }


def test_sync_creates_when_event_does_not_exist():
    google_client = FakeGoogleClient()
    service = SyncService(FakeSettings(), FakeApiClient([_raw_fixture()]), google_client, EventMappingRepository())
    result = service.sync()
    assert result.events_created == 11
    assert result.events_updated == 0
    assert result.events_skipped == 0
    assert google_client.created[0]["colorId"] == "8"
    assert google_client.created[1]["colorId"] == "5"
    assert google_client.created[2]["summary"] == "Possível Brasil: 16 Avos (Brasil em 1º do grupo)"


def test_sync_creates_brazil_projection_fixtures_when_api_fetch_fails():
    google_client = FakeGoogleClient()
    service = SyncService(FakeSettings(), FailingApiClient(), google_client, EventMappingRepository())

    result = service.sync()

    assert result.fixtures_read == 0
    assert result.events_created == 9
    assert result.events_updated == 0
    assert result.events_skipped == 0
    assert result.errors == ["football-data fixtures: football-data down"]
    assert len(google_client.created) == 9
    assert all(event["colorId"] == "5" for event in google_client.created)


def test_sync_skips_when_signature_matches():
    service = SyncService(FakeSettings(), FakeApiClient([_raw_fixture()]), FakeGoogleClient(), EventMappingRepository())
    normalized = service.normalize_fixture(_raw_fixture())
    event_body = service._build_event_body(normalized, normalized.signature())
    existing_event = {
        "id": "evt-1",
        "extendedProperties": {
            "private": {"fixture_id": "123", "signature": normalized.signature()}
        },
        "colorId": "8",
        "summary": event_body["summary"],
        "description": event_body["description"],
        "location": event_body["location"],
    }
    google_client = FakeGoogleClient(existing_events=[existing_event])
    service = SyncService(FakeSettings(), FakeApiClient([_raw_fixture()]), google_client, EventMappingRepository())
    result = service.sync()
    assert result.events_created == 9
    assert result.events_updated == 1
    assert result.events_skipped == 1


def test_sync_updates_when_signature_changes():
    existing_event = {
        "id": "evt-1",
        "extendedProperties": {"private": {"fixture_id": "123", "signature": "stale-signature"}},
    }
    google_client = FakeGoogleClient(existing_events=[existing_event])
    service = SyncService(
        FakeSettings(),
        FakeApiClient([_raw_fixture()]),
        google_client,
        EventMappingRepository(),
    )
    result = service.sync()
    assert result.events_created == 9
    assert result.events_updated == 2
    assert result.events_skipped == 0


def test_normalize_fixture_parses_basic_fields():
    service = SyncService(FakeSettings(), FakeApiClient([]), FakeGoogleClient(), EventMappingRepository())
    fixture = service.normalize_fixture(_raw_fixture())
    assert fixture.fixture_id == "123"
    assert fixture.status == "scheduled"
    assert fixture.home.name == "Brasil"
    assert fixture.home.flag == "🇧🇷"
    assert fixture.away.name == "França"
    assert fixture.away.flag == "🇫🇷"
    assert fixture.kickoff_utc == datetime(2026, 6, 11, 18, 0, tzinfo=timezone.utc)
    assert fixture.round_name == "Fase de Grupos - Grupo A"


def test_build_location_omits_world():
    service = SyncService(FakeSettings(), FakeApiClient([]), FakeGoogleClient(), EventMappingRepository())
    fixture = service.normalize_fixture(_raw_fixture())
    world_fixture = NormalizedFixture(**{**fixture.__dict__, "venue": FixtureVenue(stadium="", city="", country="World")})
    assert service._build_location(world_fixture) == ""


def test_brazil_calendar_ignores_undefined_knockout_fixture():
    fixture = _raw_fixture()
    fixture["homeTeam"] = {"name": "To Be Determined", "shortName": "A definir", "tla": None}
    fixture["awayTeam"] = {"name": "Argentina", "shortName": "Argentina", "tla": "ARG"}
    fixture["stage"] = "LAST_16"
    fixture["group"] = None
    google_client = FakeGoogleClient()
    service = SyncService(FakeSettings(), FakeApiClient([fixture]), google_client, EventMappingRepository())
    result = service.sync()
    assert result.events_created == 10
    assert len(google_client.created) == 10


def test_brazil_calendar_accepts_brazil_name_from_api():
    fixture = _raw_fixture()
    fixture["homeTeam"] = {"name": "Brazil", "shortName": "Brazil", "tla": "BRA"}
    google_client = FakeGoogleClient()
    service = SyncService(FakeSettings(), FakeApiClient([fixture]), google_client, EventMappingRepository())
    result = service.sync()
    assert result.events_created == 11


def test_brazil_real_fixture_replaces_matching_projection_event():
    real_fixture = _raw_fixture()
    real_fixture["id"] = 456
    real_fixture["utcDate"] = "2026-07-05T20:00:00Z"
    real_fixture["stage"] = "LAST_16"
    real_fixture["group"] = None
    real_fixture["venue"] = "MetLife Stadium"
    real_fixture["awayTeam"] = {"name": "Sweden", "shortName": "Sweden", "tla": "SWE"}

    service = SyncService(FakeSettings(), FakeApiClient([]), FakeGoogleClient(), EventMappingRepository())
    projected_fixture = next(
        fixture
        for fixture in build_brazil_projection_fixtures(FakeSettings.default_timezone)
        if fixture.fixture_id == "brazil-projection-first-last-16"
    )
    projected_body = service._build_event_body(projected_fixture, projected_fixture.signature(), "5")
    projected_event = {
        **projected_body,
        "id": "projection-event-1",
    }
    google_client = FakeGoogleClient(existing_events=[projected_event])

    service = SyncService(
        FakeSettings(),
        FakeApiClient([real_fixture]),
        google_client,
        EventMappingRepository(),
    )
    result = service.sync()

    assert result.events_created == 9
    assert result.events_updated == 1
    assert google_client.updated[0][0] == "projection-event-1"
    updated_body = google_client.updated[0][1]
    assert updated_body["summary"] == "Oitavas de Final: Brasil 🇧🇷 x Suécia 🇸🇪"
    assert updated_body["extendedProperties"]["private"]["fixture_id"] == "456"
    created_fixture_ids = {
        event["extendedProperties"]["private"]["fixture_id"] for event in google_client.created
    }
    assert "brazil-projection-first-last-16" not in created_fixture_ids


def test_brazil_projection_fixtures_include_single_final():
    fixtures = build_brazil_projection_fixtures(FakeSettings.default_timezone)
    assert len(fixtures) == 9
    final_fixtures = [fixture for fixture in fixtures if fixture.round_name == "Final"]
    assert len(final_fixtures) == 1
    assert final_fixtures[0].fixture_id == "brazil-projection-final"
    assert final_fixtures[0].kickoff_local.isoformat() == "2026-07-19T16:00:00-03:00"
