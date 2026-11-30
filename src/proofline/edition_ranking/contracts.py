from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Rated:
    key: str
    score: float
    channel: str
    linked: int
    mentions: int

    def __post_init__(self):
        if not isfinite(self.score) or self.score < 0:
            raise ValueError("档案编目分数必须为有限非负数")
        if self.linked < 0 or self.mentions < 0:
            raise ValueError("匹配词与引用数量不能为负")

    def audit_row(self, parents, location):
        strongest = sorted(parents, key=lambda item: (-item[0], item[1]))
        return {
            "id": self.key,
            "score": round(self.score, 8),
            "source_count": self.linked,
            "matched_count": self.mentions,
            "kind": self.channel,
            "linked_from": list(dict.fromkeys(key for _, key in strongest)),
            "role": "主检索证据" if self.mentions or not strongest else "关联补刊证据",
            "page_key": [location["published"], location["edition"], location["page"]],
        }


def ordered(records, lookup):
    return sorted(records,key=lambda hit:(-hit.score,lookup[hit.key]["published"],lookup[hit.key]["page"],hit.key))
