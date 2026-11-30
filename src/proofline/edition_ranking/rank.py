from collections import defaultdict
from .contracts import Rated, ordered


def assign(indexed, hits, links):
    by_key={row["id"]:row for row in indexed}
    choices=[]
    contributions=defaultdict(list)
    for result in hits:
        ref=result["id"]
        entry=by_key[ref]
        links_for=links.get(ref,[])
        for event in links_for:
            contributions[event["id"]].append((result["recall"] * (0.72 ** event["depth"]),ref))
        score=5*result["recall"]+0.05*len(result["terms"])+0.12*result["event_match"]
        choices.append(Rated(ref,score,entry["kind"],len(links_for),len(result["terms"])))
    preferred = {row.key for row in choices}
    for ref, parent_values in contributions.items():
        if ref in preferred:
            continue
        strongest = max(value for value, _ in parent_values)
        choices.append(Rated(ref,5*strongest,by_key[ref]["kind"],0,0))
    return ordered(choices,by_key), dict(contributions)


def editions(ranked, index, limit):
    if type(limit) is not int or not 1 <= limit <= 12:
        raise ValueError("编目查阅单限制为 1–12 份")
    representatives=[]
    cache=set()
    for item in ranked:
        source=index[item.key]
        key=source["published"],source["edition"],source["page"],source["city_key"]
        if key in cache:
            continue
        representatives.append(item)
        cache.add(key)
        if len(representatives)==limit:
            break
    return representatives



def coverage(eligible, chosen, sources):
    kept = {entry.key for entry in chosen}
    groups = defaultdict(list)
    for item in eligible:
        location = sources[item.key]
        groups[(location["city_key"], location["published"], location["edition"], location["page"])].append(item.key)
    return [
        {"city": signature[0], "issue": signature[1], "edition": signature[2],
         "page": signature[3], "competing_items": len(keys),
         "selected": next((key for key in keys if key in kept), None),
         "omitted": [key for key in keys if key not in kept]}
        for signature, keys in groups.items()
    ]
