from hashlib import sha256
from importlib import import_module
from json import dumps, loads
from pathlib import Path
from typing import Any

from .work_order import MODULES

DATA = Path(__file__).resolve().parents[2] / 'sample_data' / 'cases.json'


def cases() -> dict[str, dict[str, Any]]:
    return loads(DATA.read_text(encoding='utf-8'))


def execute(case: dict, through: str | None = None, limit: int | None = None) -> dict:
    if through is not None and through not in MODULES:
        raise KeyError(through)
    if limit is not None and not 1 <= limit <= 100:
        raise ValueError('返回条数须为 1–100')
    query = case.get('query')
    if not isinstance(query, str) or len(query) > 500:
        raise ValueError('查询必须是至多 500 个字符的文本')
    encoded = dumps(case, sort_keys=True, ensure_ascii=False, allow_nan=False)
    prior = {}
    for stage in MODULES:
        service = import_module(f'.{stage}.service', __package__)
        prior[stage] = service.run(case, prior)
        if stage == through:
            break
    decision = prior.get(next(reversed(MODULES)), {})
    ranked = decision.get('results', [])
    return {
        'run_id': sha256(encoded.encode()).hexdigest()[:16],
        'case': case.get('name', '现场请求'),
        'query': query,
        'result_count': len(ranked),
        'results': ranked[:limit] if limit is not None else ranked,
        'decision': {key: value for key, value in decision.items() if key != 'results'},
        'stages': prior,
    }


def replay(case_key: str, query: str | None = None, **options) -> dict:
    samples = cases()
    if case_key not in samples:
        raise KeyError(case_key)
    request = samples[case_key]
    if query is not None:
        request = request | {'query': query}
    return execute(request, **options)
