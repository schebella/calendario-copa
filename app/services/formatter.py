from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.models.fixture_models import NormalizedFixture, Participant


def _display_name(participant: Participant) -> str:
    suffix = f" {participant.flag}" if participant.flag else ""
    return f"{participant.name}{suffix}"


def _title_phase_prefix(round_name: str) -> str:
    prefixes = [
        "16 Avos",
        "Oitavas de Final",
        "Quartas de Final",
        "Semifinais",
        "Final",
        "3º e 4º Lugar",
    ]
    for prefix in prefixes:
        if round_name.startswith(prefix):
            return prefix
    return ""


def build_event_title(fixture: NormalizedFixture) -> str:
    home = _display_name(fixture.home)
    away = _display_name(fixture.away)
    phase_prefix = _title_phase_prefix(fixture.round_name)
    if fixture.status == "finished" and fixture.score.home is not None and fixture.score.away is not None:
        matchup = f"{home} {fixture.score.home} x {fixture.score.away} {away}"
    else:
        matchup = f"{home} x {away}"
    if phase_prefix:
        return f"{phase_prefix}: {matchup}"
    return matchup


def build_event_description(fixture: NormalizedFixture) -> str:
    now = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")
    return (
        f"{fixture.round_name}\n\n"
        f"Última atualização: {now}\n\n"
        "Desenvolvido por Matheus Schebella"
    )


def build_projected_event_title(fixture: NormalizedFixture) -> str:
    projection = fixture.raw_payload.get("projection", {})
    scenario_label = projection.get("scenario_label", "Brasil")
    return f"Possível Brasil: {fixture.round_name} ({scenario_label})"


def build_projected_event_description(fixture: NormalizedFixture) -> str:
    projection = fixture.raw_payload.get("projection", {})
    scenario_label = projection.get("scenario_label", "Brasil")
    return (
        f"{fixture.round_name}\n\n"
        f"Cenário: {scenario_label}\n"
        "Evento provisório baseado na tabela publicada pelo G1.\n"
        "Será atualizado quando o confronto oficial sair.\n\n"
        f"Fonte: {fixture.source_link}\n\n"
        "Desenvolvido por Matheus Schebella"
    )
