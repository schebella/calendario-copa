from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EventRecord:
    event_id: str
    fixture_id: str
    signature: str
    raw_event: dict[str, Any]


class EventMappingRepository:
    def build_fixture_map(self, events: list[dict[str, Any]]) -> dict[str, EventRecord]:
        mapping: dict[str, EventRecord] = {}
        for event in events:
            private_props = event.get("extendedProperties", {}).get("private", {})
            fixture_id = private_props.get("fixture_id")
            if not fixture_id:
                continue
            mapping[str(fixture_id)] = EventRecord(
                event_id=event["id"],
                fixture_id=str(fixture_id),
                signature=private_props.get("signature", ""),
                raw_event=event,
            )
        return mapping
