from collections import Counter
from .snapshot import archived, scoped


def run(case, prior):
    req=prior["issue_request"]
    notices, excluded=archived(case["archive"],req)
    records=scoped(notices,req)
    editions=Counter(r["edition"] for r in records if r["in_scope"])
    series = Counter(r["kind"] for r in records)
    trace = {
        "观察到的目录行": len(case["archive"]),
        "去重后的有效目录": len(notices),
        "超出刊期或区域": len(notices) - len(records),
        "仅可用于关联的目录": len(records) - sum(editions.values()),
    }
    return {"kind_counts":dict(series), "trace":trace,"records":records,"excluded":excluded,"editions":dict(editions),
            "summary":{"目录记录":len(notices),"可作主证据版面":sum(editions.values()),"检索范围内记录":len(records)}}
