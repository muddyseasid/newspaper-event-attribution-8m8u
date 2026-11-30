import re
from unicodedata import normalize
from .contracts import Search


def segments(raw):
    content = normalize("NFKC", raw).casefold().replace("“", '"').replace("”", '"')
    if content.count('"') % 2:
        raise ValueError("短语引号缺少另一端")
    if '""' in content:
        raise ValueError("完整短语不能为空")
    terms = re.findall(r'"([^"]+)"|([\w-]+)', content)
    return list(dict.fromkeys((phrase or token).strip() for phrase, token in terms))


def entity_scope(roots, aliases):
    reverse = {}
    for conventional, spellings in aliases.items():
        key = normalize("NFKC", conventional).casefold()
        for phrase in [conventional,*spellings]:
            norm = normalize("NFKC", phrase).casefold()
            if norm in reverse and key != reverse[norm]:
                raise ValueError(f"地名别称指向多个归档实体：{phrase}")
            reverse[norm] = key
    result = []
    for root in roots:
        identifier = normalize("NFKC",root).casefold()
        result.append(reverse.get(identifier, identifier))
    return sorted(set(result)), reverse


def parse(raw, lookup, names):
    req = Search.read(raw)
    terms = tuple(segments(lookup))
    if not terms and not req.event:
        raise ValueError("至少填写一个检索词或事件编号")
    if any(len(word) > 64 for word in terms):
        raise ValueError("单个词组最多 64 字")
    if len(terms)>40:
        raise ValueError("检索关键词不能超过 40 项")
    city_names, reverse = entity_scope(req.cities, names)
    return req, terms, city_names, reverse



def scope_summary(req, city_names, terms):
    window = (req.through - req.from_day).days + 1
    return {
        "检索词": len(terms),
        "明确地区": len(city_names),
        "刊期天数": window,
        "主结果版次": list(req.editions) or ["全部版次"],
        "可展开勘误": req.include_corrections,
        "事件编号": req.event or None,
    }
