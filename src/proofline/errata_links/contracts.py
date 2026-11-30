from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, order=True)
class Edge:
    base: str
    corrected_by: str
    kind: str
    logged: datetime

    @classmethod
    def read(cls, data):
        clock=datetime.fromisoformat(data["archived_at"])
        if clock.utcoffset() is None:
            raise ValueError("补刊关系登记必须指明时区")
        if data["type"] not in {"corrects","adds"}:
            raise ValueError("补刊关系只支持勘误和附刊")
        return cls(data["source"],data["target"],data["type"],clock.astimezone(timezone.utc))

    def implausible(self, entries):
        if self.base not in entries or self.corrected_by not in entries:
            return "MISSING_ISSUE"
        before, after = entries[self.base], entries[self.corrected_by]
        if self.base==self.corrected_by:
            return "SELF_REFERENCE"
        if after["published"] < before["published"]:
            return "INVERTED_CHRONOLOGY"
        if self.kind=="corrects" and after["kind"]!="correction":
            return "WRONG_TARGET_KIND"
        first_event = before.get("event_id")
        second_event = after.get("event_id")
        if first_event and second_event and first_event != second_event:
            return "LINK_EVENT_CONFLICT"
        if before.get("city_key") != after.get("city_key"):
            return "LINK_REGION_CONFLICT"
        return None
