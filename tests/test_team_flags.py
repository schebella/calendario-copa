from app.services.team_flags import country_to_flag, resolve_team_presentation


def test_country_to_flag_known_aliases() -> None:
    assert country_to_flag("Brasil") == "🇧🇷"
    assert country_to_flag("France") == "🇫🇷"
    assert country_to_flag("USA") == "🇺🇸"
    assert country_to_flag("IR Iran") == "🇮🇷"
    assert country_to_flag("Austria") == "🇦🇹"
    assert country_to_flag("Jordan") == "🇯🇴"
    assert country_to_flag("South Korea") == "🇰🇷"


def test_country_to_flag_unknown_returns_empty_string() -> None:
    assert country_to_flag("Winner Group A") == ""


def test_resolve_team_presentation_uses_tla_for_portuguese_name_and_flag() -> None:
    presentation = resolve_team_presentation(name="Germany", tla="GER", fallback_name="Germany")
    assert presentation.name == "Alemanha"
    assert presentation.flag == "🇩🇪"


def test_resolve_team_presentation_handles_special_cases() -> None:
    presentation = resolve_team_presentation(name="Congo DR", tla="COD", fallback_name="Congo DR")
    assert presentation.name == "República Democrática do Congo"
    assert presentation.flag == "🇨🇩"


def test_resolve_team_presentation_handles_jordan() -> None:
    presentation = resolve_team_presentation(name="Jordan", tla="JOR", fallback_name="Jordan")
    assert presentation.name == "Jordânia"
    assert presentation.flag == "🇯🇴"


def test_resolve_team_presentation_handles_austria() -> None:
    presentation = resolve_team_presentation(name="Austria", tla="AUT", fallback_name="Austria")
    assert presentation.name == "Áustria"
    assert presentation.flag == "🇦🇹"
