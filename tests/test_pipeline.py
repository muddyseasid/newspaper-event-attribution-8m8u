import json
from os import environ
from pathlib import Path
from subprocess import run
from sys import executable

from fastapi.testclient import TestClient
import pytest

from proofline.api import app
from proofline.pipeline import cases, replay
from proofline.work_order import MODULES, UI

client = TestClient(app)


@pytest.mark.parametrize('case_key', ['normal', 'edge', 'empty'])
def test_replay_uses_the_same_record_as_live_request(case_key):
    response = client.get('/api/replay/' + case_key)
    assert response.status_code == 200
    report = response.json()
    assert report == client.post('/api/run', json=cases()[case_key]).json()
    assert set(report['stages']) == set(MODULES)
    assert report['result_count'] == len(report['results'])
    for candidate in report['results']:
        assert {'id', 'title', 'score'}.issubset(candidate)
    assert len({row['id'] for row in report['results']}) == len(report['results'])


def test_replay_finds_candidates_and_keeps_empty_case_empty():
    normal = replay('normal')
    edge = replay('edge')
    empty = replay('empty')
    assert len(normal['results']) >= 2
    assert normal['results'] != edge['results']
    assert empty['results'] == []
    assert client.get('/api/replay/normal?limit=1').json()['results'] == normal['results'][:1]


def test_module_evidence_available_without_running_following_stages():
    for stage in MODULES:
        output = client.get('/api/module/' + stage)
        assert output.status_code == 200
        assert output.json()['evidence'] == json.loads(json.dumps(replay('normal')['stages'][stage]))
    assert client.get('/api/stages/unknown').status_code == 404


def test_exports_match_the_response_and_preserve_empty_header():
    response = client.get('/api/export/normal.json')
    assert response.status_code == 200
    assert 'attachment' in response.headers['content-disposition']
    assert response.json()['results'] == replay('normal')['results']
    feed = client.get('/api/export/normal.jsonl').text.splitlines()
    assert [json.loads(row)['id'] for row in feed[1:]] == [row['id'] for row in replay('normal')['results']]
    assert client.get('/api/export/empty.csv').text.splitlines() == ['id,title,score']


def test_bad_queries_are_rejected_at_request_boundary():
    assert client.get('/api/replay/missing').status_code == 404
    assert client.get('/api/replay/normal?limit=0').status_code == 422
    assert client.post('/api/run', json={'query': 13}).status_code == 422
    assert client.post('/api/run', json={'query': 'a' * 501}).status_code == 422


def test_cli_parity_and_local_docs():
    process = run([executable, '-m', 'proofline.cli', 'replay', 'normal'], check=True, capture_output=True,
                  text=True, env=environ | {'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')})
    assert json.loads(process.stdout) == client.get('/api/replay/normal').json()
    assert '/openapi.json' in client.get('/docs').text
    assert len(client.get('/openapi.json').json()['paths']) >= 12
    assert client.get('/').status_code == (200 if UI else 404)
