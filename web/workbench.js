'use strict';
const byId = id => document.getElementById(id);
const control = {cases: [], modules: [], report: null, request: 0, stage: '', selected: 0, query: ''};
const titles = {
    id: '编号', score: '排序分', reason: '入选依据', reasons: '入选依据', zone: '分区',
    liters: '用水量（升）', starts_at: '开始', ends_at: '结束', soil_deficit_mm: '土壤缺水（毫米）',
    sold_on: '成交日期', sale_price: '成交价', adjusted_price: '折算价', weight: '样本权重',
    condition: '成色', date: '原刊日期', edition: '版次', excerpt: '原文摘录', citations: '出处',
    procedure: '返修工艺', approval: '放行结论', paper_lot: '纸批', same_lot: '同批纸张',
    zone_matches: '匹配部位', recurrence_risk: '复发风险', known_followups: '已回访批数',
    delay_min: '延后（分钟）', shifted_kwh: '移动电量（千瓦时）', recovery_buffer_kw: '回补余量（千瓦）',
    event_peak_before_kw: '原事件峰值（千瓦）', event_peak_after_kw: '新事件峰值（千瓦）',
    outlet: '阀门', crew_walk_min: '班组步行（分钟）', minutes: '处理时长', cost: '成本',
    volume: '归卷', status: '归卷状态', reason: '归卷依据', claims: '勘误链主张',
    direct_event_id: '原刊事件号', volumes: '卷册分组', pending: '留待核稿件', audit: '归卷审计',
    movements: '改卷移动', late_relations: '晚到关系', voided_relations: '失效关系',
    malformed_relations: '畸形登记', from_volume: '原卷', to_volume: '改归卷',
    event_id: '事件号', issues: '卷内稿件', root: '起源稿件', relationship: '关系',
    depth: '链深', weight: '链路权重', locator: '馆藏定位'
};
const number = new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 3});
function element(tag, value, className = '') {
    const part = document.createElement(tag);
    if (className) part.className = className;
    if (value !== null && value !== undefined) part.textContent = value;
    return part;
}
function text(value) {
    if (typeof value === 'number') return number.format(value);
    if (typeof value === 'boolean') return value ? '是' : '否';
    if (value == null || value === '') return '—';
    if (Array.isArray(value) && value.every(item => typeof item !== 'object')) return value.join('、') || '—';
    if (typeof value === 'object') return JSON.stringify(value);
    return value;
}
async function get(route) {
    const response = await fetch(route, {headers: {Accept: 'application/json'}});
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '请检查查询内容');
    return data;
}
function createNavigation() {
    const target = byId('steps');
    const overview = element('button', document.body.dataset.overview);
    overview.type = 'button';
    overview.dataset.stage = '';
    const links = control.modules.map(module => {
        const step = element('button', module.label);
        step.type = 'button';
        step.dataset.stage = module.key;
        step.setAttribute('aria-pressed', 'false');
        return step;
    });
    target.replaceChildren(overview, ...links);
    target.addEventListener('click', event => {
        const item = event.target.closest('button');
        if (!item) return;
        control.stage = item.dataset.stage;
        draw();
    });
}
function scenario(key) {
    return control.cases.find(item => item.key === key);
}
function updateDownloads() {
    const key = byId('case').value;
    const original = scenario(key)?.query;
    const suffix = original === control.query ? '' : '?' + new URLSearchParams({query: control.query});
    for (const link of document.querySelectorAll('[data-export]')) {
        link.href = `/api/export/${encodeURIComponent(key)}.${link.dataset.export}${suffix}`;
        link.removeAttribute('aria-disabled');
    }
}
async function run() {
    const key = byId('case').value;
    const query = byId('query').value;
    const request = ++control.request;
    byId('status').textContent = '正在检索';
    byId('app-content').setAttribute('aria-busy', 'true');
    try {
        const report = await get(`/api/replay/${encodeURIComponent(key)}?${new URLSearchParams({query})}`);
        if (request !== control.request) return;
        Object.assign(control, {report, selected: 0, query});
        document.body.dataset.loaded = key;
        byId('status').textContent = `回放完成 · ${report.run_id}`;
        updateDownloads();
        draw();
    } catch (error) {
        if (request === control.request) byId('status').textContent = error.message;
    } finally {
        if (request === control.request) byId('app-content').setAttribute('aria-busy', 'false');
    }
}
function fieldTable(values, omit = new Set()) {
    const list = element('dl', null, 'data-pairs');
    for (const [name, value] of Object.entries(values || {})) {
        if (omit.has(name)) continue;
        list.append(element('dt', titles[name] || name.replaceAll('_', ' ')), element('dd', text(value)));
    }
    return list;
}
function presentStage(data) {
    const sections = document.createDocumentFragment();
    for (const [key, value] of Object.entries(data || {})) {
        const section = element('details', null, 'stage-field');
        section.append(element('summary', `${titles[key] || key.replaceAll('_', ' ')}${Array.isArray(value) ? ` · ${value.length}` : ''}`));
        const content = element('pre', typeof value === 'string' ? value : JSON.stringify(value, null, 2));
        section.append(content);
        sections.append(section);
    }
    if (!sections.childNodes.length) sections.append(element('p', '此阶段没有记录。', 'empty'));
    byId('stage-evidence').replaceChildren(sections);
}
function draw() {
    const report = control.report;
    if (!report) return;
    byId('case-name').textContent = report.case;
    byId('k1').textContent = report.result_count;
    byId('k2').textContent = formatMetric(report);
    byId('k3').textContent = report.results.length ? text(report.results[0].score) : '—';
    byId('k4').textContent = Object.keys(report.stages).length;
    for (const step of byId('steps').children) {
        step.setAttribute('aria-pressed', String(step.dataset.stage === control.stage));
    }
    byId('overview').hidden = !!control.stage;
    byId('stage-view').hidden = !control.stage;
    if (control.stage) {
        const module = control.modules.find(item => item.key === control.stage);
        byId('stage-name').textContent = module.label;
        byId('stage-purpose').textContent = module.purpose;
        presentStage(report.stages[control.stage]);
        return;
    }
    const output = byId('candidates');
    const items = report.results.map((candidate, index) => renderCandidate(candidate, index, report));
    for (const [index, item] of items.entries()) {
        item.dataset.candidate = String(index);
        item.setAttribute('aria-pressed', String(control.selected === index));
        item.addEventListener('click', () => selection(index, report));
    }
    output.replaceChildren(...items);
    if (!items.length) output.append(element('p', document.body.dataset.empty, 'empty'));
    selection(control.selected, report);
}
function selection(index, report) {
    control.selected = index;
    for (const node of document.querySelectorAll('[data-candidate]')) {
        node.setAttribute('aria-pressed', String(Number(node.dataset.candidate) === index));
    }
    const candidate = report.results[index];
    byId('candidate-name').textContent = candidate?.title || '本单据无可用候选';
    byId('candidate-detail').replaceChildren(candidate ? describeCandidate(candidate, report) : element('p', '切换处理阶段查看未入选的原因。', 'empty'));
}
async function boot() {
    try {
        [control.cases, control.modules] = await Promise.all([get('/api/cases'), get('/api/modules')]);
        const select = byId('case');
        for (const option of control.cases) select.add(new Option(option.name, option.key));
        select.value = 'normal';
        createNavigation();
        byId('query').value = scenario(select.value).query;
        select.addEventListener('change', () => {
            byId('query').value = scenario(select.value).query;
            run();
        });
        byId('form').addEventListener('submit', event => {
            event.preventDefault();
            run();
        });
        if (byId('print')) byId('print').addEventListener('click', () => window.print());
        await run();
    } catch (error) {
        byId('status').textContent = error.message;
    }
}
boot();
