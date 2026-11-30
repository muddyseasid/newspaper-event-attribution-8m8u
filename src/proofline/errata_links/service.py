from .thread import adjacency,lineage


def run(case, prior):
    request=prior["issue_request"]
    if not request["include_corrections"]:
        return {"chains":{},"rejected":[],"summary":{"展开稿件":0,"补刊记录":0,"排除关系":0}}
    network, anomalies=adjacency(prior["imprint_archive"]["records"],case["links"],request["as_at"])
    work=prior["headline_postings"]["hits"]
    chains={hit["id"]:lineage(hit["id"],network) for hit in work}
    complete = sum(len(entry) for entry in chains.values())
    referenced = {step["id"] for path in chains.values() for step in path}
    longest = max((step["depth"] for path in chains.values() for step in path), default=0)
    unique_trace = {"不同勘误条目": len(referenced), "最远关联层数": longest}
    return {"chains":chains,"rejected":anomalies,"trace":unique_trace,
            "summary":{"展开稿件":sum(bool(chain) for chain in chains.values()),"补刊记录":complete,"排除关系":len(anomalies)}}
