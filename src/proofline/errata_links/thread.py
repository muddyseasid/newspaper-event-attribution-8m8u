from collections import defaultdict, deque
from datetime import datetime
from .contracts import Edge


def adjacency(stock, references, stamped):
    by_id={r["id"]:r for r in stock}
    out=defaultdict(list)
    independent=[]
    at=datetime.fromisoformat(stamped)
    if at.utcoffset() is None:
        raise ValueError("补刊索引截止时点须指明时区")
    clean = set()
    for line, reference in enumerate(references, 1):
        try:
            clean.add(Edge.read(reference))
        except (KeyError, TypeError, ValueError):
            independent.append({"line": line, "reason": "MALFORMED_LINK"})
    chosen=set()
    for edge in sorted(clean):
        issue="LINK_NOT_CATALOGUED" if edge.logged>at else edge.implausible(by_id)
        if issue:
            independent.append({"id":edge.corrected_by,"source":edge.base,"reason":issue})
        else:
            chosen.add((edge.base,edge.corrected_by,edge.kind))
    for source,target,kind in sorted(chosen):
        if any(path["id"] == source for path in lineage(target, out)):
            independent.append({"id": target, "source": source, "reason": "CIRCULAR_REFERENCE"})
            continue
        out[source].append((target, kind))
    return out,independent


def lineage(seed, network):
    found={seed}
    queue=deque([(seed,0)])
    paths=[]
    while queue:
        current,depth=queue.popleft()
        for target,relation in network.get(current,[]):
            if target not in found:
                found.add(target)
                queue.append((target,depth+1))
                paths.append({"id":target,"via":current,"relationship":relation,"depth":depth+1})
    return paths
