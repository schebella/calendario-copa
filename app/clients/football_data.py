from __future__ import annotations

import logging
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import Settings

LOGGER = logging.getLogger(__name__)


class FootballDataClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retries))
        self.session.headers.update(
            {
                "X-Auth-Token": settings.football_data_auth_token,
                "Accept": "application/json",
            }
        )

    def fetch_world_cup_fixtures(self) -> list[dict[str, Any]]:
        url = (
            f"{self.settings.football_data_base_url}/competitions/"
            f"{self.settings.football_data_competition_code}/matches"
        )
        params = {"season": self.settings.football_data_season}
        LOGGER.info("Fetching fixtures", extra={"url": url, "params": params})
        response = self.session.get(
            url, params=params, timeout=self.settings.request_timeout_seconds
        )
        response.raise_for_status()
        payload = response.json()
        fixtures = payload.get("matches", [])
        LOGGER.info(
            "Fixtures fetched",
            extra={
                "count": len(fixtures),
                "competition": (payload.get("competition") or {}).get("code"),
                "filters": payload.get("filters", {}),
            },
        )
        return fixtures
