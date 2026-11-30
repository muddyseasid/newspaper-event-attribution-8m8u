from collections import Counter
from .contracts import link_reference
from .folio import evidence_issues, handoff


def run(case, prior):
    choices=prior["edition_ranking"]["ranked"]
    source={r["id"]:r for r in prior["imprint_archive"]["records"]}
    details=prior["headline_postings"]["hits"]
    terms={item["id"]:item["terms"] for item in details}
    links=prior["errata_links"]
    results=[]
    for record in choices:
        ref=record["id"]
        extra = [link_reference(path, source[path["id"]]) for path in links["chains"].get(ref, [])]
        results.append(handoff(record,source[ref],terms.get(ref,prior["issue_request"]["keywords"]),case.get("historical_terms",{}),extra))
    return {"results":results,"citation_audit":evidence_issues(results),"rejected":links["rejected"],"by_edition":dict(Counter(row["edition"] for row in results)),
            "status":"ARCHIVE_CITATIONS_READY" if results else "NO_ISSUE_IN_SCOPE",
            "summary":{"版面证据":len(results),"关联勘误":sum(len(r["corrections"]) for r in results),"排除引用":len(links["rejected"])}}
