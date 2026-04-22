from __future__ import annotations

import re
from dataclasses import dataclass

ALIASES = {
    "argentina": "AR",
    "australia": "AU",
    "austria": "AT",
    "bosnia and herzegovina": "BA",
    "bosnia-herzegovina": "BA",
    "belgium": "BE",
    "brazil": "BR",
    "brasil": "BR",
    "cape verde": "CV",
    "cape verde islands": "CV",
    "cameroon": "CM",
    "canada": "CA",
    "congo dr": "CD",
    "costa rica": "CR",
    "colombia": "CO",
    "croatia": "HR",
    "curacao": "CW",
    "czech republic": "CZ",
    "czechia": "CZ",
    "denmark": "DK",
    "ecuador": "EC",
    "egypt": "EG",
    "england": "GB",
    "france": "FR",
    "germany": "DE",
    "ghana": "GH",
    "haiti": "HT",
    "iraq": "IQ",
    "iran": "IR",
    "ir iran": "IR",
    "ivory coast": "CI",
    "italy": "IT",
    "japan": "JP",
    "jordan": "JO",
    "korea": "KR",
    "korea republic": "KR",
    "mexico": "MX",
    "morocco": "MA",
    "netherlands": "NL",
    "new zealand": "NZ",
    "nigeria": "NG",
    "poland": "PL",
    "paraguay": "PY",
    "portugal": "PT",
    "qatar": "QA",
    "saudi arabia": "SA",
    "senegal": "SN",
    "serbia": "RS",
    "south korea": "KR",
    "spain": "ES",
    "scotland": "GB",
    "switzerland": "CH",
    "tunisia": "TN",
    "turkey": "TR",
    "turkiye": "TR",
    "united states": "US",
    "united states of america": "US",
    "uzbekistan": "UZ",
    "uruguay": "UY",
    "usa": "US",
    "wales": "GB",
}

TLA_TO_ALPHA2 = {
    "ALG": "DZ",
    "ARG": "AR",
    "AUS": "AU",
    "AUT": "AT",
    "BEL": "BE",
    "BIH": "BA",
    "BRA": "BR",
    "CAN": "CA",
    "CIV": "CI",
    "COD": "CD",
    "COL": "CO",
    "CPV": "CV",
    "CRC": "CR",
    "CRO": "HR",
    "CUB": "CU",
    "CUR": "CW",
    "CZE": "CZ",
    "ECU": "EC",
    "EGY": "EG",
    "ENG": "GB",
    "ESP": "ES",
    "FRA": "FR",
    "GER": "DE",
    "GHA": "GH",
    "HAI": "HT",
    "IRQ": "IQ",
    "IRN": "IR",
    "JOR": "JO",
    "JPN": "JP",
    "KOR": "KR",
    "MAR": "MA",
    "MEX": "MX",
    "NED": "NL",
    "NOR": "NO",
    "NZL": "NZ",
    "PAN": "PA",
    "PAR": "PY",
    "POR": "PT",
    "QAT": "QA",
    "RSA": "ZA",
    "SCO": "GB",
    "SEN": "SN",
    "SUI": "CH",
    "SWE": "SE",
    "TUR": "TR",
    "TUN": "TN",
    "URU": "UY",
    "USA": "US",
    "UZB": "UZ",
}

TLA_TO_PT_BR = {
    "ALG": "Argélia",
    "ARG": "Argentina",
    "AUS": "Australia",
    "AUT": "Áustria",
    "BEL": "Bélgica",
    "BIH": "Bósnia e Herzegovina",
    "BRA": "Brasil",
    "CAN": "Canadá",
    "CIV": "Costa do Marfim",
    "COD": "República Democrática do Congo",
    "COL": "Colômbia",
    "CPV": "Cabo Verde",
    "CRC": "Costa Rica",
    "CRO": "Croácia",
    "CUB": "Cuba",
    "CUR": "Curaçao",
    "CZE": "Tchequia",
    "ECU": "Equador",
    "EGY": "Egito",
    "ENG": "Inglaterra",
    "ESP": "Espanha",
    "FRA": "França",
    "GER": "Alemanha",
    "GHA": "Gana",
    "HAI": "Haiti",
    "IRQ": "Iraque",
    "IRN": "Irã",
    "JOR": "Jordânia",
    "JPN": "Japão",
    "KOR": "Coreia do Sul",
    "MAR": "Marrocos",
    "MEX": "México",
    "NED": "Países Baixos",
    "NOR": "Noruega",
    "NZL": "Nova Zelândia",
    "PAN": "Panamá",
    "PAR": "Paraguai",
    "POR": "Portugal",
    "QAT": "Catar",
    "RSA": "África do Sul",
    "SCO": "Escócia",
    "SEN": "Senegal",
    "SUI": "Suíça",
    "SWE": "Suécia",
    "TUR": "Turquia",
    "TUN": "Tunísia",
    "URU": "Uruguai",
    "USA": "Estados Unidos",
    "UZB": "Uzbequistão",
}

NAME_TO_PT_BR = {
    "argentina": "Argentina",
    "australia": "Australia",
    "austria": "Áustria",
    "belgium": "Bélgica",
    "bosnia and herzegovina": "Bósnia e Herzegovina",
    "brazil": "Brasil",
    "canada": "Canadá",
    "cape verde": "Cabo Verde",
    "colombia": "Colômbia",
    "congo dr": "República Democrática do Congo",
    "costa rica": "Costa Rica",
    "croatia": "Croácia",
    "curacao": "Curaçao",
    "czechia": "Tchequia",
    "czech republic": "Tchequia",
    "ecuador": "Equador",
    "egypt": "Egito",
    "england": "Inglaterra",
    "france": "França",
    "germany": "Alemanha",
    "ghana": "Gana",
    "haiti": "Haiti",
    "iraq": "Iraque",
    "iran": "Irã",
    "ir iran": "Irã",
    "ivory coast": "Costa do Marfim",
    "japan": "Japão",
    "jordan": "Jordânia",
    "korea republic": "Coreia do Sul",
    "mexico": "México",
    "morocco": "Marrocos",
    "netherlands": "Países Baixos",
    "new zealand": "Nova Zelândia",
    "norway": "Noruega",
    "panama": "Panamá",
    "paraguay": "Paraguai",
    "portugal": "Portugal",
    "qatar": "Catar",
    "saudi arabia": "Arábia Saudita",
    "scotland": "Escócia",
    "senegal": "Senegal",
    "south africa": "África do Sul",
    "south korea": "Coreia do Sul",
    "spain": "Espanha",
    "sweden": "Suécia",
    "switzerland": "Suíça",
    "tunisia": "Tunísia",
    "turkey": "Turquia",
    "turkiye": "Turquia",
    "united states": "Estados Unidos",
    "usa": "Estados Unidos",
    "uruguay": "Uruguai",
    "uzbekistan": "Uzbequistão",
}


@dataclass(frozen=True)
class TeamPresentation:
    name: str
    flag: str
    code: str


def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def _flag_from_alpha2(country_code: str | None) -> str:
    if not country_code or not re.fullmatch(r"[A-Z]{2}", country_code):
        return ""
    return "".join(chr(127397 + ord(char)) for char in country_code)


def country_to_flag(name: str | None) -> str:
    if not name:
        return ""
    normalized = _normalize_name(name)
    country_code = ALIASES.get(normalized)
    if not country_code and re.fullmatch(r"[A-Za-z]{2}", normalized):
        country_code = normalized.upper()
    return _flag_from_alpha2(country_code)


def resolve_team_presentation(
    name: str | None = None, tla: str | None = None, fallback_name: str | None = None
) -> TeamPresentation:
    normalized_name = _normalize_name(name) if name else ""
    normalized_fallback = _normalize_name(fallback_name) if fallback_name else ""
    code = (tla or "").strip().upper()

    if code in TLA_TO_PT_BR:
        pt_name = TLA_TO_PT_BR[code]
        alpha2 = TLA_TO_ALPHA2.get(code, "")
        return TeamPresentation(name=pt_name, flag=_flag_from_alpha2(alpha2), code=code)

    for candidate in [normalized_name, normalized_fallback]:
        if not candidate:
            continue
        pt_name = NAME_TO_PT_BR.get(candidate)
        alpha2 = ALIASES.get(candidate)
        if pt_name:
            return TeamPresentation(name=pt_name, flag=_flag_from_alpha2(alpha2), code=code)

    chosen_name = name or fallback_name or "A definir"
    return TeamPresentation(name=chosen_name, flag=country_to_flag(chosen_name), code=code)
