from dataclasses import asdict
from unicodedata import combining, normalize
from .contracts import Passage,catalogue_key


def clipping(body, keywords, historical):
    surfaces=[(term,normalize("NFKC",unit).casefold()) for term in keywords for unit in [term,*historical.get(term,[])]]
    if not body:
        return []
    plain, offsets = fold_with_origin(body)
    segments = []
    for term, normalized in surfaces:
        if not normalized:
            continue
        begin=plain.find(normalized)
        if begin>=0:
            left = offsets[begin][0]
            right = offsets[begin + len(normalized) - 1][1]
            segments.append(Passage(left,right,body[left:right],term))
    if not segments:
        fallback = min((body.index(s)+1 for s in ("。","\n","！") if s in body),default=len(body))
        segments.append(Passage(0,fallback,body[:fallback],"正文首句"))
    if not all(fragment.readback(body) for fragment in segments):
        raise ValueError("编目证据无法从原版回读")
    return [asdict(p) for p in sorted(set(segments),key=lambda k:(k.start,k.end,k.origin))]


def handoff(item, source, keywords, vocab, following):
    text=source["extract"]
    return {**item,"title":source["headline"],"source":catalogue_key(source),"event":source["event_id"],
            "published":source["published"],"edition":source["edition"],"page":source["page"],
            "citations":clipping(text,keywords,vocab),"archive_excerpt":text,"corrections":following,
            "reasons":[f"检索到 {item['matched_count']} 个关键词", f"关联 {len(following)} 份勘误或补刊"]}



def fold_with_origin(body):
    folded, offsets = [], []
    start = 0
    while start < len(body):
        end = start + 1
        while end < len(body) and combining(body[end]):
            end += 1
        normalized = normalize("NFKC", body[start:end]).casefold()
        folded.append(normalized)
        offsets.extend([(start, end)] * len(normalized))
        start = end
    return "".join(folded), offsets


def evidence_issues(results):
    return {
        "精确字符定位": sum(any(citation["origin"] != "正文首句" for citation in result["citations"]) for result in results),
        "首句用作回查线索": [result["id"] for result in results
                            if result["citations"] and result["citations"][0]["origin"] == "正文首句"],
        "关联原刊定位": sorted({ref["locator"] for result in results for ref in result["corrections"]}),
    }
