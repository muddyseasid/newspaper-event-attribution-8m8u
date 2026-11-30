from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from .exports import evidence_json, outcomes_jsonl, shortlist_csv
from .pipeline import cases, execute, replay
from .work_order import CODE, MODULES, PROJECT, ROLE, UI

app = FastAPI(title=PROJECT, summary=ROLE, docs_url=None, redoc_url=None)
Limit = Annotated[int, Query(ge=1, le=100)]


def request_error(error):
    if isinstance(error, KeyError):
        return HTTPException(404, '案例、模块或字段不存在：' + str(error.args[0]))
    return HTTPException(422, str(error) or '请求字段不符合业务契约')


@app.get('/healthz')
def health():
    return {'status': 'ok', 'project': CODE, 'modules': len(MODULES)}


@app.get('/api/cases')
def list_cases():
    return [{'key': key, 'name': sample['name'], 'query': sample['query']} for key, sample in cases().items()]


@app.get('/api/modules')
def list_modules():
    return [{'key': key, **meta} for key, meta in MODULES.items()]


@app.get('/api/replay/{case_key}')
def replay_request(case_key: str, query: Annotated[str | None, Query(max_length=500)] = None, limit: Limit = 30):
    try:
        return replay(case_key, query, limit=limit)
    except (KeyError, ValueError, TypeError) as error:
        raise request_error(error) from error


@app.post('/api/run')
def live_request(case: Annotated[dict, Body()], limit: Limit = 30):
    try:
        return execute(case, limit=limit)
    except KeyError as error:
        raise HTTPException(422, '缺少必要业务字段：' + str(error.args[0])) from error
    except (ValueError, TypeError, OverflowError, ArithmeticError) as error:
        raise request_error(error) from error


@app.get('/api/stages/{stage}')
def stage_evidence(stage: str, case_key: str = 'normal', query: Annotated[str | None, Query(max_length=500)] = None):
    try:
        report = replay(case_key, query, through=stage)
        return {'run_id': report['run_id'], 'stage': stage, 'evidence': report['stages'][stage]}
    except (KeyError, ValueError, TypeError) as error:
        raise request_error(error) from error


for key, metadata in MODULES.items():
    def attach_stage(module, description):
        def finish(case_key: str = 'normal'):
            return stage_evidence(module, case_key)
        app.add_api_route('/api/module/' + module, finish, methods=['GET'], name=module, summary=description)
    attach_stage(key, metadata['label'])


@app.get('/api/export/{case_key}.{kind}')
def download(case_key: str, kind: str, query: Annotated[str | None, Query(max_length=500)] = None):
    formats = {'csv': ('text/csv', shortlist_csv), 'json': ('application/json', evidence_json),
               'jsonl': ('application/x-ndjson', outcomes_jsonl)}
    try:
        mime, converter = formats[kind]
        report = replay(case_key, query)
    except (KeyError, ValueError, TypeError) as error:
        raise request_error(error) from error
    name = f'{CODE}-{report["run_id"]}.{kind}'
    return Response(converter(report), media_type=mime, headers={'Content-Disposition': f'attachment; filename="{name}"'})


@app.get('/docs', response_class=PlainTextResponse, include_in_schema=False)
def docs(request: Request):
    origin = str(request.base_url).rstrip('/')
    examples = [f'{PROJECT} · {ROLE}', '', 'OpenAPI     ' + origin + '/openapi.json', '']
    for route in ('/healthz', '/api/cases', '/api/replay/normal', '/api/replay/edge', '/api/replay/empty'):
        examples.append('GET         ' + origin + route)
    examples.extend(('', 'POST        ' + origin + '/api/run', '            完整案例 JSON', '', '业务模块'))
    examples.extend(f'GET         {origin}/api/module/{key}  {meta["label"]}' for key, meta in MODULES.items())
    return '\n'.join(examples) + '\n'


if UI:
    static = Path(__file__).resolve().parents[2] / 'web'
    app.mount('/assets', StaticFiles(directory=static), name='assets')

    @app.get('/', include_in_schema=False)
    def workbench():
        return FileResponse(static / 'index.html')
