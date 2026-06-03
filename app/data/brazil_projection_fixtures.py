from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.models.fixture_models import FixtureScore, FixtureVenue, NormalizedFixture, Participant

G1_BRAZIL_PATHS_SOURCE_URL = (
    "https://g1.globo.com/mundo/noticia/2026/06/01/"
    "10-dias-para-a-copa-do-mundo-quando-sao-os-jogos-do-brasil-e-quais-os-adversarios.ghtml"
)


@dataclass(frozen=True)
class BrazilProjectionFixture:
    fixture_id: str
    scenario: str
    scenario_label: str
    round_name: str
    kickoff_local: datetime
    city: str


def _kickoff(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=ZoneInfo("America/Sao_Paulo"))


BRAZIL_PROJECTION_FIXTURES = [
    BrazilProjectionFixture(
        fixture_id="brazil-projection-first-last-32",
        scenario="first",
        scenario_label="Brasil em 1º do grupo",
        round_name="16 Avos",
        kickoff_local=_kickoff(2026, 6, 29, 14),
        city="Houston",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-first-last-16",
        scenario="first",
        scenario_label="Brasil em 1º do grupo",
        round_name="Oitavas de Final",
        kickoff_local=_kickoff(2026, 7, 5, 17),
        city="New Jersey/Nova York",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-first-quarter-finals",
        scenario="first",
        scenario_label="Brasil em 1º do grupo",
        round_name="Quartas de Final",
        kickoff_local=_kickoff(2026, 7, 11, 18),
        city="Miami",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-first-semi-finals",
        scenario="first",
        scenario_label="Brasil em 1º do grupo",
        round_name="Semifinais",
        kickoff_local=_kickoff(2026, 7, 15, 16),
        city="Atlanta",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-second-last-32",
        scenario="second",
        scenario_label="Brasil em 2º do grupo",
        round_name="16 Avos",
        kickoff_local=_kickoff(2026, 6, 29, 22),
        city="Monterrey",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-second-last-16",
        scenario="second",
        scenario_label="Brasil em 2º do grupo",
        round_name="Oitavas de Final",
        kickoff_local=_kickoff(2026, 7, 4, 14),
        city="Houston",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-second-quarter-finals",
        scenario="second",
        scenario_label="Brasil em 2º do grupo",
        round_name="Quartas de Final",
        kickoff_local=_kickoff(2026, 7, 9, 17),
        city="Boston",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-second-semi-finals",
        scenario="second",
        scenario_label="Brasil em 2º do grupo",
        round_name="Semifinais",
        kickoff_local=_kickoff(2026, 7, 14, 16),
        city="Dallas",
    ),
    BrazilProjectionFixture(
        fixture_id="brazil-projection-final",
        scenario="both",
        scenario_label="Brasil em 1º ou 2º do grupo",
        round_name="Final",
        kickoff_local=_kickoff(2026, 7, 19, 16),
        city="New Jersey/Nova York",
    ),
]


def build_brazil_projection_fixtures(default_timezone: str) -> list[NormalizedFixture]:
    timezone = ZoneInfo(default_timezone)
    brazil = Participant(name="Brasil", flag="🇧🇷", code="BRA", is_placeholder=False)
    opponent = Participant(name="A definir", flag="", code="", is_placeholder=True)
    return [
        NormalizedFixture(
            fixture_id=projection.fixture_id,
            kickoff_utc=projection.kickoff_local.astimezone(ZoneInfo("UTC")),
            kickoff_local=projection.kickoff_local.astimezone(timezone),
            original_timezone="America/Sao_Paulo",
            round_name=projection.round_name,
            status="scheduled",
            status_long="Projeção",
            home=brazil,
            away=opponent,
            score=FixtureScore(home=None, away=None),
            venue=FixtureVenue(stadium="", city=projection.city, country=""),
            source_link=G1_BRAZIL_PATHS_SOURCE_URL,
            raw_payload={
                "projection": {
                    "scenario": projection.scenario,
                    "scenario_label": projection.scenario_label,
                    "source": "G1",
                }
            },
        )
        for projection in BRAZIL_PROJECTION_FIXTURES
    ]
