from dataclasses import dataclass
from collections import Counter
from unicodedata import normalize


def canonical(phrase):
    return normalize("NFKC",phrase).casefold()


@dataclass(frozen=True)
class Hit:
    key: str
    groups: tuple[str, ...]
    lexical_frequency: float
    event_exact: bool
    title_groups: tuple[str, ...] = ()
    body_groups: tuple[str, ...] = ()

    def explain(self, strength):
        return {
            "id": self.key,
            "terms": list(self.groups),
            "event_match": self.event_exact,
            "matched_in_title": list(self.title_groups),
            "matched_in_body": list(self.body_groups),
            "lexical_frequency": round(self.lexical_frequency, 9),
            "recall": round(strength, 9),
        }


def indexed_fragments(row, vocabulary):
    headline, body = canonical(row["headline"]),canonical(row["extract"])
    heading_counts=Counter({word:headline.count(word) for word in vocabulary})
    body_counts=Counter({word:body.count(word) for word in vocabulary})
    return heading_counts,body_counts
