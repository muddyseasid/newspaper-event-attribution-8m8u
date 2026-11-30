from datetime import datetime

from ..errata_links.thread import ledger
from .contracts import catalogue_locator
from .dossier import build_assignments, diff_movements, group_volumes, mark_voided


def _cutoff(request):
    instant = datetime.fromisoformat(request['as_at'])
    if instant.utcoffset() is None:
        raise ValueError('归卷截止时点须指明时区')
    return instant


def _partition(case, cutoff):
    """把关系登记切成当前有效边、失效边、晚到边和畸形登记。"""
    edges, malformed = ledger(case.get('links', []))
    active, voided, late = [], [], []
    for edge in sorted(edges):
        if edge.voided():
            voided.append((edge.base, edge.corrected_by, edge.kind))
            continue
        if edge.late_for(cutoff):
            late.append({'id': edge.corrected_by, 'source': edge.base, 'type': edge.kind,
                         'reason': 'LATE_RELATION' if edge.logged > cutoff else 'LATE_EFFECTIVE_RELATION'})
            continue
        active.append((edge.base, edge.corrected_by, edge.kind))
    return active, voided, late, malformed


def _merge_citation(candidate, assignment, source):
    row = assignment.as_row()
    row.update({
        'score': candidate['score'],
        'title': source['headline'],
        'published': source['published'],
        'edition': source['edition'],
        'page': source['page'],
        'source': catalogue_locator(source),
        'archive_excerpt': source['extract'],
        'citations': candidate.get('citations', []),
    })
    return row


def run(case, prior):
    request = prior['issue_request']
    cutoff = _cutoff(request)
    candidates = prior['archive_citations']['results']
    issues = [row['id'] for row in candidates]
    records = {row['id']: row for row in prior['imprint_archive']['records']}

    active_edges, voided_edges, late, malformed = _partition(case, cutoff)
    # 基线：假设失效关系仍然有效，模拟失效前的原时点归卷
    baseline_edges = [*active_edges, *voided_edges]
    before = build_assignments(issues, records, baseline_edges)
    after_raw = build_assignments(issues, records, active_edges)
    after = mark_voided(after_raw, voided_edges)
    movements = diff_movements(before, after)

    by_assignment = {row.issue: row for row in after}
    results = [_merge_citation(candidate, by_assignment[candidate['id']], records[candidate['id']])
               for candidate in candidates]
    grouping = group_volumes(after)
    audit = {
        'late_relations': late,
        'voided_relations': [{'source': base, 'id': target, 'type': kind} for base, target, kind in voided_edges],
        'malformed_relations': malformed,
        'movements': movements,
        'cutoff': cutoff.isoformat(),
    }
    filed = sum(1 for row in after if row.status == 'filed')
    return {
        'results': results,
        **grouping,
        'audit': audit,
        'status': 'DOSSIER_FILING_READY' if results else 'NO_ISSUE_IN_SCOPE',
        'summary': {
            '归卷稿件': filed,
            '留待核稿件': len(after) - filed,
            '卷数': len(grouping['volumes']),
            '失效牵连移动': len(movements),
            '晚到关系排除': len(late),
        },
    }
