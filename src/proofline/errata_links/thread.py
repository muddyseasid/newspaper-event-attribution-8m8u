from collections import defaultdict, deque
from datetime import datetime
from .contracts import Edge


def ledger(references):
    """解析全部关系登记，逐条保留原始行号；畸形登记单独标注，不进入任何图。"""
    edges, malformed = [], []
    for line, reference in enumerate(references, 1):
        try:
            edges.append(Edge.read(reference))
        except (KeyError, TypeError, ValueError):
            malformed.append({'line': line, 'reason': 'MALFORMED_LINK'})
    return edges, malformed


def adjacency(stock, references, stamped):
    by_id = {r['id']: r for r in stock}
    out = defaultdict(list)
    independent = []
    at = datetime.fromisoformat(stamped)
    if at.utcoffset() is None:
        raise ValueError('补刊索引截止时点须指明时区')
    clean, malformed = ledger(references)
    independent.extend(malformed)
    chosen = set()
    for edge in sorted(clean):
        if edge.voided():
            independent.append({'id': edge.corrected_by, 'source': edge.base,
                                'type': edge.kind, 'reason': 'LINK_VOIDED'})
            continue
        if edge.logged > at:
            reason = 'LATE_RELATION'
        elif edge.effective_at is not None and edge.effective_at > at:
            reason = 'LATE_EFFECTIVE_RELATION'
        else:
            reason = edge.implausible(by_id)
        if reason:
            independent.append({'id': edge.corrected_by, 'source': edge.base,
                                'type': edge.kind, 'reason': reason})
        else:
            chosen.add((edge.base, edge.corrected_by, edge.kind))
    for source, target, kind in sorted(chosen):
        if any(path['id'] == source for path in lineage(target, out)):
            independent.append({'id': target, 'source': source, 'reason': 'CIRCULAR_REFERENCE'})
            continue
        out[source].append((target, kind))
    return out, independent


def lineage(seed, network):
    found = {seed}
    queue = deque([(seed, 0)])
    paths = []
    while queue:
        current, depth = queue.popleft()
        for target, relation in network.get(current, []):
            if target not in found:
                found.add(target)
                queue.append((target, depth + 1))
                paths.append({'id': target, 'via': current, 'relationship': relation, 'depth': depth + 1})
    return paths
