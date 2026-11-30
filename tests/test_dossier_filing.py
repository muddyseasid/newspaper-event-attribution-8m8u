from proofline.dossier_filing.contracts import ARBITRATION_MARGIN, DEPTH_DECAY, PENDING_BROKEN_LINK, PENDING_CONFLICT, PENDING_NO_EVENT
from proofline.dossier_filing.dossier import (
    arbitrate,
    build_assignments,
    claims_for,
    diff_movements,
    group_volumes,
    mark_voided,
    reverse_graph,
)


def record(key, event='', kind='original'):
    return {'id': key, 'event_id': event, 'kind': kind, 'published': '1982-11-01',
            'city': '柳埠', 'edition': '晨刊', 'page': 1}


def test_direct_event_id_files_issue_and_different_events_never_merge():
    records = {'A': record('A', 'F1'), 'B': record('B', 'F2')}
    assignments = build_assignments(['A', 'B'], records, [])
    volumes = group_volumes(assignments)['volumes']
    assert volumes == [{'event_id': 'F1', 'issues': ['A']}, {'event_id': 'F2', 'issues': ['B']}]


def test_missing_event_id_is_recovered_through_correction_chain():
    # 旧刊漏号，多追几层勘误后由带号原刊找回
    records = {'A': record('A', 'F1'), 'C': record('C', kind='correction'), 'D': record('D')}
    edges = [('A', 'C', 'corrects'), ('C', 'D', 'adds')]
    assignments = {row.issue: row for row in build_assignments(['A', 'C', 'D'], records, edges)}
    assert assignments['C'].volume == 'F1'
    assert assignments['D'].volume == 'F1'
    chain = claims_for('D', records, reverse_graph(edges))
    assert [claim.root for claim in chain] == ['A']
    assert chain[0].depth == 2
    assert chain[0].weight == round(DEPTH_DECAY ** 2, 9)


def test_two_event_chains_pointing_at_one_issue_are_arbitrated_by_weight():
    # 同地两件事都指向同一篇缺号稿：浅层强证据胜过三层之外的弱证据
    records = {'S1': record('S1', 'F1'), 'S2': record('S2', 'F2'),
               'M': record('M'), 'N': record('N'), 'X': record('X')}
    edges = [('S1', 'X', 'corrects'),
             ('S2', 'M', 'corrects'), ('M', 'N', 'adds'), ('N', 'X', 'adds')]
    assignments = {row.issue: row for row in build_assignments(['X'], records, edges)}
    assert assignments['X'].volume == 'F1'
    claims = claims_for('X', records, reverse_graph(edges))
    shallow = next(c for c in claims if c.root == 'S1')
    deep = next(c for c in claims if c.root == 'S2')
    assert shallow.weight >= deep.weight * ARBITRATION_MARGIN


def test_equal_weight_competing_events_stay_pending_for_manual_review():
    records = {'S1': record('S1', 'F1'), 'S2': record('S2', 'F2'), 'X': record('X', kind='correction')}
    edges = [('S1', 'X', 'corrects'), ('S2', 'X', 'corrects')]
    assignments = {row.issue: row for row in build_assignments(['X'], records, edges)}
    assert assignments['X'].status == 'pending'
    assert assignments['X'].reason == PENDING_CONFLICT
    assert arbitrate(assignments['X'].claims)[0] is None


def test_orphan_issue_without_event_or_chain_is_held_back():
    records = {'L': record('L')}
    assignments = build_assignments(['L'], records, [])
    assert assignments[0].status == 'pending'
    assert assignments[0].reason == PENDING_NO_EVENT


def test_voided_relation_triggers_recalculation_and_moves_issue_out_of_volume():
    records = {'A': record('A', 'F1'), 'D': record('D')}
    voided = [('A', 'D', 'adds')]
    before = build_assignments(['D'], records, voided)
    assert before[0].volume == 'F1'
    after_raw = build_assignments(['D'], records, [])
    after = mark_voided(after_raw, voided)
    assert after[0].status == 'pending'
    assert after[0].reason == PENDING_BROKEN_LINK
    movements = diff_movements(before, after)
    assert movements == [{'id': 'D', 'from_volume': 'F1', 'to_volume': None,
                          'status': 'pending', 'reason': PENDING_BROKEN_LINK}]


def test_other_chain_keeps_filing_when_one_of_several_relations_is_voided():
    # 失效一条链后仍有另一事件的有效链，稿件改归新卷而非留待核
    # 失效前：F1 为一层强证据，F2 隔三层为弱证据，原稿归 F1；F1 链失效后改归 F2
    records = {'A': record('A', 'F1'), 'B': record('B', 'F2'),
               'M': record('M'), 'N': record('N'), 'D': record('D')}
    voided = [('A', 'D', 'adds')]
    active = [('B', 'M', 'adds'), ('M', 'N', 'adds'), ('N', 'D', 'adds')]
    before = build_assignments(['D'], records, [*active, *voided])
    after = mark_voided(build_assignments(['D'], records, active), voided)
    movements = diff_movements(before, after)
    assert before[0].volume == 'F1'
    assert after[0].volume == 'F2'
    assert movements[0]['from_volume'] == 'F1' and movements[0]['to_volume'] == 'F2'


def test_cyclic_chain_is_visited_once():
    records = {'A': record('A', 'F1'), 'B': record('B'), 'C': record('C')}
    edges = [('A', 'B', 'corrects'), ('B', 'C', 'adds'), ('C', 'B', 'adds')]
    # 环路上的 B 被重复访问时不会重新入队，带号起源 A 仍只产出一条主张
    claims = claims_for('C', records, reverse_graph(edges))
    assert [claim.root for claim in claims] == ['A']
    assert build_assignments(['C'], records, edges)[0].volume == 'F1'


def test_same_root_reached_by_two_paths_keeps_shallowest_claim():
    records = {'A': record('A', 'F1'), 'B': record('B'), 'C': record('C'), 'X': record('X')}
    edges = [('A', 'X', 'corrects'), ('A', 'B', 'adds'), ('B', 'X', 'adds')]
    claims = claims_for('X', records, reverse_graph(edges))
    roots = {(claim.root, claim.depth) for claim in claims}
    assert ('A', 1) in roots
    assert all(not (root == 'A' and depth == 2) for root, depth in roots)
