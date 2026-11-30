from dataclasses import dataclass
from datetime import date, datetime, timezone


def issue_clock(raw):
    obj = datetime.fromisoformat(raw)
    if obj.utcoffset() is None:
        raise ValueError("目录快照的截止时点须有时区")
    return obj.astimezone(timezone.utc)


@dataclass(frozen=True)
class Search: 
    from_day: date
    through: date
    as_at: datetime
    cities: tuple[str, ...]
    editions: tuple[str, ...]
    include_corrections: bool
    event: str

    @classmethod
    def read(cls, req):
        first,last = date.fromisoformat(req["from_day"]),date.fromisoformat(req["through"])
        if first > last or (last-first).days > 366:
            raise ValueError("刊期范围须为正且最多 366 日")
        edits = names(req, "edition", 4)
        if any(e not in {"晨刊", "晚刊", "补刊", "专页"} for e in edits):
            raise ValueError("版次名称需来自刊期登记")
        city_names = names(req, "cities", 20)
        corrections = req.get("include_corrections", True)
        if type(corrections) is not bool:
            raise ValueError("是否展开勘误须填写布尔值")
        event = req.get("event", "")
        if not isinstance(event, str) or len(event) > 48:
            raise ValueError("事件编号不能超过 48 字")
        return cls(first, last, issue_clock(req["as_at"]), city_names, edits, corrections, event.strip())


def names(source, field, maximum):
    raw = source.get(field, [])
    if not isinstance(raw, list) or len(raw) > maximum:
        raise ValueError(f"{field} 须为最多 {maximum} 条的名单")
    if any(not isinstance(value, str) or not value.strip() for value in raw):
        raise ValueError(f"{field} 不允许空白或非文本条目")
    return tuple(sorted({value.strip() for value in raw}))
