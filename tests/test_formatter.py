from datetime import datetime, timezone

from app.models.fixture_models import FixtureScore, FixtureVenue, NormalizedFixture, Participant
from app.services.formatter import build_event_description, build_event_title


def _fixture(status: str, home_score: int | None = None, away_score: int | None = None) -> NormalizedFixture:
    kickoff = datetime(2026, 6, 11, 18, 0, tzinfo=timezone.utc)
    return NormalizedFixture(
        fixture_id="100",
        kickoff_utc=kickoff,
        kickoff_local=kickoff,
        original_timezone="UTC",
        round_name="Group Stage",
        status=status,
        status_long="Match Finished" if status == "finished" else "Not Started",
        home=Participant(name="Brasil", flag="🇧🇷", code="BRA", is_placeholder=False),
        away=Participant(name="França", flag="🇫🇷", code="FRA", is_placeholder=False),
        score=FixtureScore(home=home_score, away=away_score),
        venue=FixtureVenue(stadium="Azteca", city="Mexico City", country="Mexico"),
        source_link="https://example.com",
        raw_payload={},
    )


def test_build_event_title_before_match() -> None:
    assert build_event_title(_fixture("scheduled")) == "Brasil 🇧🇷 x França 🇫🇷"


def test_build_event_title_after_match() -> None:
    assert build_event_title(_fixture("finished", 2, 1)) == "Brasil 🇧🇷 2 x 1 França 🇫🇷"


def test_build_event_title_prefixes_knockout_stage() -> None:
    fixture = _fixture("scheduled")
    fixture = NormalizedFixture(**{**fixture.__dict__, "round_name": "Oitavas de Final"})
    assert build_event_title(fixture) == "Oitavas de Final: Brasil 🇧🇷 x França 🇫🇷"


def test_build_event_description_includes_fixture_id() -> None:
    description = build_event_description(_fixture("live", 1, 0))
    assert "fixture_id:" not in description
    assert "Fonte:" not in description
    assert "Cidade:" not in description
    assert "Pais sede:" not in description
    assert "Placar atual:" not in description
    assert "Estadio:" not in description
    assert "Horário original:" not in description
    assert "Horário em Brasília:" not in description
    assert "Fase: " not in description
    assert description.startswith("Group Stage\n\nÚltima atualização: ")
    assert "Última atualização:" in description
    assert description.endswith("Desenvolvido por Matheus Schebella")
