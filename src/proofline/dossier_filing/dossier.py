from collections import defaultdict, deque

from .contracts import ARBITRATION_MARGIN, DEPTH_DECAY, PENDING_BROKEN_LINK, PENDING_CONFLICT, PENDING_NO_EVENT, Assignment, Claim


def reverse_graph(edges):
    """由有效勘误边构造反向邻接表：target -> [(source, kind)]。"""
    backward = defaultdict(list)
    for base, target, kind in edges:
        backward[target].append((base, kind))
    return backward


def claims_for(issue, records, backward):
    """沿反向勘误链收集所有带事件号原刊对该稿的归属主张。

    同一起源经多条路径到达时只保留最浅（权重最高）的一条，避免重复计数。
    """
    best = {}
    queue = deque([(issue, 0)])
    seen = {issue}
    while queue:
        current, depth = queue.popleft()
        for base, kind in sorted(backward.get(current, [])):
            if base in seen:
                continue
            seen.add(base)
            next_depth = depth + 1
            event = records.get(base, {}).get('event_id') or ''
            weight = DEPTH_DECAY ** next_depth
            if event and (base not in best or next_depth < best[base].depth):
                best[base] = Claim(event, base, next_depth, kind, weight)
            queue.append((base, next_depth))
    return tuple(sorted(best.values(), key=lambda claim: (claim.depth, claim.root)))


def arbitrate(claims):
    """多个事件号同指一篇缺号稿时，由系统按链路权重判断归哪一卷。"""
    totals = defaultdict(float)
    for claim in claims:
        totals[claim.event_id] += claim.weight
    ranking = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    winner, top_weight = ranking[0]
    runner_up = ranking[1][1] if len(ranking) > 1 else 0.0
    if runner_up == 0.0 or top_weight >= runner_up * ARBITRATION_MARGIN:
        return winner, '系统按勘误链权重裁决归卷'
    return None, PENDING_CONFLICT


def assign_issue(issue, records, backward):
    entry = records[issue]
    direct = entry.get('event_id') or ''
    claims = claims_for(issue, records, backward)
    if direct:
        # 原刊自带事件号：直接归卷，且不同事件号的原刊永不并卷
        return Assignment(issue, direct, 'filed', '原刊登记事件号直接归卷', direct, ())
    if not claims:
        return Assignment(issue, None, 'pending', PENDING_NO_EVENT, '', ())
    if len({claim.event_id for claim in claims}) == 1:
        only = claims[0].event_id
        return Assignment(issue, only, 'filed', '沿勘误链追溯到单一事件号', '', claims)
    volume, reason = arbitrate(claims)
    if volume is None:
        return Assignment(issue, None, 'pending', reason, '', claims)
    return Assignment(issue, volume, 'filed', reason, '', claims)


def build_assignments(issues, records, active_edges):
    backward = reverse_graph(active_edges)
    return [assign_issue(issue, records, backward) for issue in issues]


def group_volumes(assignments):
    volumes = defaultdict(list)
    pending = []
    for item in assignments:
        if item.status == 'filed':
            volumes[item.volume].append(item.issue)
        else:
            pending.append(item.as_row())
    return {
        'volumes': [{'event_id': event, 'issues': sorted(ids)} for event, ids in sorted(volumes.items())],
        'pending': pending,
    }


def diff_movements(before, after):
    """关系失效后重算：找出受牵连而改归或移出的稿件。"""
    earlier = {row.issue: row for row in before}
    movements = []
    for current in after:
        previous = earlier.get(current.issue)
        if previous is None or previous.volume == current.volume:
            continue
        movements.append({
            'id': current.issue,
            'from_volume': previous.volume,
            'to_volume': current.volume,
            'status': current.status,
            'reason': current.reason,
        })
    return sorted(movements, key=lambda row: row['id'])


def mark_voided(assignments, voided_edges):
    """失效关系直接指向的缺号稿：若重算后已无有效勘误证据则留待人工核；
    仍有其他有效链的稿件按重算结果改归，不误伤。"""
    direct_targets = {target for _base, target, _kind in voided_edges}
    updated = []
    for item in assignments:
        if item.issue in direct_targets and not item.direct_event and not item.claims:
            updated.append(Assignment(item.issue, None, 'pending', PENDING_BROKEN_LINK,
                                      item.direct_event, item.claims))
        else:
            updated.append(item)
    return updated
