from collections import defaultdict, Counter
from dataclasses import asdict
from unicodedata import normalize
from datetime import date
from .contracts import Entry, published_on


def archived(rows, req):
    buckets = defaultdict(lambda:defaultdict(set))
    rejected = Counter()
    cutoff = published_on(req["as_at"])
    for stored in rows:
        try:
            row = Entry.load(stored)
        except (KeyError,ValueError,TypeError,AttributeError):
            rejected["BAD_ARCHIVE_RECORD"] += 1
            continue
        if row.logged > cutoff:
            rejected["NOT_CATALOGUED"] += 1
        else:
            buckets[row.issue][row.rev].add(row)
    variants = []
    for key, revision_rows in sorted(buckets.items()):
        best = revision_rows[max(revision_rows)]
        if len(best) != 1:
            rejected["ARCHIVE_REVISION_CONFLICT"] += 1
        else:
            variants.append(next(iter(best)))
    return variants, dict(rejected)


def scoped(variants, req):
    first,last = date.fromisoformat(req["from_day"]),date.fromisoformat(req["through"])
    expected = set(req["city_keys"])
    formats = set(req["editions"])
    origin = []
    for signed in variants:
        city = normalize("NFKC",signed.city).casefold()
        city = req["known_cities"].get(city,city)
        entry = asdict(signed)
        permitted = first <= signed.published <= last and (not expected or city in expected)
        entry["in_scope"] = permitted and (not formats or signed.edition in formats)
        entry.update(published=signed.published.isoformat(),logged=signed.logged.isoformat(),city_key=city,id=signed.issue)
        if permitted:
            origin.append(entry)
    return origin
