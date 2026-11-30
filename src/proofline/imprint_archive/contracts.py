from dataclasses import dataclass
from datetime import date, datetime, timezone


def published_on(stamp):
    instant = datetime.fromisoformat(stamp)
    if instant.utcoffset() is None:
        raise ValueError("入档时间缺少时区")
    return instant.astimezone(timezone.utc)


@dataclass(frozen=True)
class Entry:
    issue: str
    rev: int
    published: date
    logged: datetime
    edition: str
    city: str
    page: int
    headline: str
    extract: str
    kind: str
    event_id: str

    @classmethod
    def load(cls, record):
        page, version = record["page"], record["revision"]
        if type(page) is not int or page < 1 or type(version) is not int or version < 1:
            raise ValueError("版面号或归档修订无效")
        if record["kind"] not in {"original","correction","addendum"} or not record["extract"].strip():
            raise ValueError("归档类型或原始摘文无效")
        for field in ("id", "headline", "city", "edition"):
            if not isinstance(record[field], str) or not record[field].strip():
                raise ValueError(f"原刊记录缺少{field}")
        publication = date.fromisoformat(record["published"])
        ingested = published_on(record["catalogued_at"])
        if ingested.date() < publication:
            raise ValueError("入档日期早于刊行日期")
        if record["edition"] not in {"晨刊", "晚刊", "补刊", "专页"}:
            raise ValueError("未知版次")
        return cls(record["id"],version,publication,ingested,
                   record["edition"],record["city"],page,record["headline"],record["extract"],record["kind"],record.get("event_id",""))
