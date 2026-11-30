from .retrieval import evidence_counts, headings, merge


def run(case, prior):
    req=prior["issue_request"]
    stock=prior["imprint_archive"]["records"]
    items=[row for row in stock if row["in_scope"]]
    retrieved=headings(items,req["keywords"],case.get("historical_terms",{}),req["target_event"])
    scores=merge(retrieved)
    chosen = [entry.explain(scores[entry.key]) for entry in retrieved]
    return {"hits":sorted(chosen,key=lambda row:(-row["recall"],row["id"])),
            "evidence_counts":evidence_counts(retrieved),
            "summary":{"关键词或实体命中":len(chosen),"实体直达":sum(r["event_match"] for r in chosen),"主证据版面":len(items)}}
