from dataclasses import dataclass

# 链路证据每深一层的折减，与版面分流口径保持一致
DEPTH_DECAY = 0.72
# 两个事件号对同一缺号稿的权重比达到该倍数才允许系统自动裁决
ARBITRATION_MARGIN = 1.5

# 留待核原因
PENDING_NO_EVENT = '缺事件号且无勘误链'
PENDING_CONFLICT = '多事件勘误链指向同一缺号稿且证据不足'
PENDING_BROKEN_LINK = '归卷所据勘误关系已失效'


@dataclass(frozen=True)
class Claim:
    """一条沿有效勘误链得到的事件归属主张。"""
    event_id: str
    root: str
    depth: int
    relation: str
    weight: float

    def as_row(self):
        return {'event_id': self.event_id, 'root': self.root, 'depth': self.depth,
                'relationship': self.relation, 'weight': round(self.weight, 9)}


@dataclass(frozen=True)
class Assignment:
    issue: str
    volume: str | None
    status: str
    reason: str
    direct_event: str
    claims: tuple[Claim, ...]

    def as_row(self):
        return {
            'id': self.issue,
            'volume': self.volume,
            'status': self.status,
            'reason': self.reason,
            'direct_event_id': self.direct_event or None,
            'claims': [claim.as_row() for claim in self.claims],
        }


def catalogue_locator(record):
    return f"{record['city']} / {record['published']} / {record['edition']} · 版 {record['page']}"
