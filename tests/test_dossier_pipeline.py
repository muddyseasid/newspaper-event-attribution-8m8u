from proofline.pipeline import replay
from proofline.errata_links.thread import adjacency, ledger
from proofline.errata_links.contracts import Edge


def _filing():
    return replay('filing')


def test_filing_case_runs_through_all_seven_stages():
    report = _filing()
    assert 'dossier_filing' in report['stages']
    assert report['result_count'] == len(report['results']) == 6
    by_id = {row['id']: row for row in report['results']}
    # 不同事件号的原刊各自成卷，不能并卷
    assert by_id['QF1']['volume'] == 'FERRY-8211'
    assert by_id['QF2']['volume'] == 'EMBANK-8211'
    assert by_id['QF3']['volume'] == 'EMBANK-8211'


def test_missing_event_issue_recovered_via_single_event_chain_or_held():
    by_id = {row['id']: row for row in _filing()['results']}
    # 同地两事件同指一篇缺号稿且权重相同：证据不足留待核
    conflict = by_id['QC1']
    assert conflict['status'] == 'pending' and conflict['volume'] is None
    assert {claim['event_id'] for claim in conflict['claims']} == {'FERRY-8211', 'EMBANK-8211'}
    # 无事件号也无勘误链的孤证留待核
    orphan = by_id['QE1']
    assert orphan['status'] == 'pending' and orphan['reason'] == '缺事件号且无勘误链'


def test_late_relations_never_participate_in_point_in_time_filing():
    report = _filing()
    audit = report['stages']['dossier_filing']['audit']
    reasons = {row['reason'] for row in audit['late_relations']}
    assert reasons == {'LATE_RELATION', 'LATE_EFFECTIVE_RELATION'}
    # 晚到关系只可能来自区外或截止后，候选稿 QD1 不得据此归卷
    by_id = {row['id']: row for row in report['results']}
    assert by_id['QD1']['status'] == 'pending'


def test_voided_relation_recalculates_and_moves_issue_out_of_volume():
    report = _filing()
    stage = report['stages']['dossier_filing']
    movements = stage['audit']['movements']
    assert movements == [{
        'id': 'QD1', 'from_volume': 'FERRY-8211', 'to_volume': None,
        'status': 'pending', 'reason': '归卷所据勘误关系已失效',
    }]
    by_id = {row['id']: row for row in report['results']}
    assert by_id['QD1']['reason'] == '归卷所据勘误关系已失效'
    assert stage['audit']['voided_relations'][0]['source'] == 'QF1'


def test_each_result_keeps_readback_evidence_and_locator():
    for row in _filing()['results']:
        assert row['source'].startswith('柳埠 /')
        excerpt = row['archive_excerpt']
        assert all(excerpt[c['start']:c['end']] == c['text'] for c in row['citations'])


def test_volumes_never_merge_distinct_event_ids():
    volumes = _filing()['decision']['volumes']
    events = {volume['event_id'] for volume in volumes}
    assert events == {'FERRY-8211', 'EMBANK-8211'}
    for volume in volumes:
        ids = set(volume['issues'])
        assert ids.isdisjoint({'QC1', 'QD1', 'QE1'})


def test_errata_stage_flags_void_and_late_relations_separately():
    report = _filing()
    records = report['stages']['imprint_archive']['records']
    from proofline.pipeline import cases
    case = cases()['filing']
    _, rejected = adjacency(records, case['links'], case['request']['as_at'])
    reasons = {row['reason'] for row in rejected}
    assert 'LINK_VOIDED' in reasons
    assert {'LATE_RELATION', 'LATE_EFFECTIVE_RELATION'}.issubset(reasons)


def test_edge_contract_accepts_void_status_and_effective_time():
    edge = Edge.read({'source': 'A', 'target': 'B', 'type': 'adds',
                      'archived_at': '2026-07-01T10:00+08:00',
                      'status': 'void', 'effective_at': '2026-12-01T00:00+08:00'})
    assert edge.voided()
    edges, malformed = ledger([{'source': 'A'},
                               {'source': 'A', 'target': 'B', 'type': 'adds',
                                'archived_at': '2026-07-01T10:00+08:00', 'status': 'unknown'}])
    assert edges == [] and len(malformed) == 2
