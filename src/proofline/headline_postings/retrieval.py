from math import log1p
from .contracts import Hit, canonical, indexed_fragments


def vocabulary(terms, historical):
    return {word:tuple(sorted({word,*[canonical(alias) for alias in historical.get(word,[]) if alias]})) for word in terms}


def headings(records, terms, aliases, wanted):
    groups=vocabulary(terms,aliases)
    if len({row["id"] for row in records}) != len(records):
        raise ValueError("建立标题目录前须按档案编号折叠修订")
    keys = {name for variants in groups.values() for name in variants}
    terms_of={row["id"]:indexed_fragments(row,keys) for row in records}
    freq={name:sum(title[name]+extract[name]>0 for title,extract in terms_of.values()) for name in keys}
    outcome=[]
    for row in records:
        ref=row["id"]
        title,text=terms_of[ref]
        title_words = tuple(word for word, variants in groups.items() if any(title[x] for x in variants))
        body_words = tuple(word for word, variants in groups.items() if any(text[x] for x in variants))
        matched = set(title_words) | set(body_words)
        good = tuple(word for word in groups if word in matched)
        score = lexical_score(good, groups, title, text, freq, len(records))
        event_exact=bool(wanted and row["event_id"]==wanted)
        if good or event_exact:
            outcome.append(Hit(ref, good, score, event_exact, title_words, body_words))
    return outcome


def merge(hits):
    text_order = sorted((h for h in hits if h.lexical_frequency), key=lambda h:(-h.lexical_frequency,h.key))
    event_order = sorted((h for h in hits if h.event_exact),key=lambda h:(-len(h.groups),h.key))
    strengths={hit.key:0.0 for hit in hits}
    for choices in (text_order,event_order):
        for place, match in enumerate(choices, 1):
            strengths[match.key]+=1/(12+place)
    return strengths



def lexical_score(terms, groups, title, body, frequencies, size):
    total = 0.0
    for term in terms:
        variants = []
        for word in groups[term]:
            frequency = 2 * title[word] + body[word]
            rarity = log1p((size + 1) / (frequencies[word] + 1))
            variants.append(rarity * frequency / (frequency + 1))
        total += max(variants, default=0.0)
    return total


def evidence_counts(evidence):
    return {
        "标题与正文都命中": sum(bool(hit.title_groups and hit.body_groups) for hit in evidence),
        "仅正文命中": sum(bool(hit.body_groups and not hit.title_groups) for hit in evidence),
        "仅标题命中": sum(bool(hit.title_groups and not hit.body_groups) for hit in evidence),
        "仅事件编号命中": sum(bool(hit.event_exact and not hit.groups) for hit in evidence),
    }
