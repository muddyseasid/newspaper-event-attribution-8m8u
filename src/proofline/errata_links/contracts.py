from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, order=True)
class Edge:
    base: str
    corrected_by: str
    kind: str
    logged: datetime
    status: str = 'active'
    effective_at: datetime | None = None

    @classmethod
    def read(cls, data):
        clock = datetime.fromisoformat(data['archived_at'])
        if clock.utcoffset() is None:
            raise ValueError('补刊关系登记必须指明时区')
        if data['type'] not in {'corrects', 'adds'}:
            raise ValueError('补刊关系只支持勘误和附刊')
        status = data.get('status', 'active')
        if status not in {'active', 'void'}:
            raise ValueError('勘误关系状态只能是 active 或 void')
        effective = None
        if data.get('effective_at') is not None:
            effective = datetime.fromisoformat(data['effective_at'])
            if effective.utcoffset() is None:
                raise ValueError('关系生效时点须指明时区')
            effective = effective.astimezone(timezone.utc)
        return cls(data['source'], data['target'], data['type'], clock.astimezone(timezone.utc),
                   status, effective)

    def voided(self):
        return self.status == 'void'

    def late_for(self, cutoff):
        """关系登记晚于入档截止，或生效时点落在截止之后，均不参与原时点归卷。"""
        if self.logged > cutoff:
            return True
        return self.effective_at is not None and self.effective_at > cutoff

    def implausible(self, entries):
        if self.base not in entries or self.corrected_by not in entries:
            return 'MISSING_ISSUE'
        before, after = entries[self.base], entries[self.corrected_by]
        if self.base == self.corrected_by:
            return 'SELF_REFERENCE'
        if after['published'] < before['published']:
            return 'INVERTED_CHRONOLOGY'
        if self.kind == 'corrects' and after['kind'] != 'correction':
            return 'WRONG_TARGET_KIND'
        first_event = before.get('event_id')
        second_event = after.get('event_id')
        if first_event and second_event and first_event != second_event:
            return 'LINK_EVENT_CONFLICT'
        if before.get('city_key') != after.get('city_key'):
            return 'LINK_REGION_CONFLICT'
        return None
