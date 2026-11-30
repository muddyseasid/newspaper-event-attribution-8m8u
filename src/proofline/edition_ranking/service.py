from .rank import assign, coverage, editions


def run(case, prior):
    directory=prior["imprint_archive"]["records"]
    by_ref={row["id"]:row for row in directory}
    eligible, explains=assign(directory,prior["headline_postings"]["hits"],prior["errata_links"]["chains"])
    narrowed=editions(eligible,by_ref,case.get("limit",8))
    return {
        "ranked": [item.audit_row(explains.get(item.key, []), by_ref[item.key]) for item in narrowed],
        "coverage": coverage(eligible, narrowed, by_ref),
        "summary": {"编目候选":len(eligible),"保留版面":len(narrowed),"可追溯补刊":len(explains)},
    }
