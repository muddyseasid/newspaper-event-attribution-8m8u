function formatMetric(report) {
    return new Set(report.results.map(row => row.edition)).size;
}
function renderCandidate(row) {
    const entry = element('button', null, 'issue candidate');
    entry.type = 'button';
    const slug = element('small', [row.published, row.edition, `版 ${row.page}`].join(' · '));
    entry.append(slug, element('strong', row.title), element('span', row.archive_excerpt));
    return entry;
}
function describeCandidate(row) {
    const article = element('div', null, 'issue-note');
    if (row.archive_excerpt) {
        const original = Array.from(row.archive_excerpt);
        const extract = element('blockquote');
        let cursor = 0;
        const spans = (row.citations || []).slice().sort((a, b) => a.start - b.start || b.end - a.end);
        for (const span of spans) {
            const quoted = original.slice(span.start, span.end).join('');
            if (span.start < cursor || span.end <= span.start || quoted !== span.text) continue;
            extract.append(document.createTextNode(original.slice(cursor, span.start).join('')));
            extract.append(element('mark', quoted));
            cursor = span.end;
        }
        extract.append(document.createTextNode(original.slice(cursor).join('')));
        article.append(extract);
    }
    article.append(element('cite', row.source));
    if (row.corrections?.length) {
        const chain = element('ol', null, 'errata-chain');
        for (const ref of row.corrections) {
            const link = element('li');
            const kind = ref.relationship === 'corrects' ? '勘误' : '补充';
            link.append(element('small', `${kind} · ${ref.published} · ${ref.edition}`), element('strong', ref.title));
            chain.append(link);
        }
        article.append(chain);
    }
    return article;
}
