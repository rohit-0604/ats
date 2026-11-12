import { ViewContext, Criterion, allTests, labels } from './models.js';
import { h, heading, section, pad, badge, link, icon, identity, identities, disclosure, bullets, dataTable, searchField, selectField, empty, assertions } from './ui.js';
import { coverageLedger } from './project.js';
function criterionInspector(ctx: ViewContext, c: Criterion): HTMLElement {
    const tests = allTests(ctx.data).filter(v => v.test.criterion_id === c.criterion_id);
    return h('aside', { class: 'criterion-inspector', 'aria-label': 'Selected criterion' }, h('div', { class: 'inspector-heading' }, badge(c.status), h('h2', {}, c.title), h('p', { class: 'small muted' }, c.rationale)), h('ol', { class: 'trace-chain' }, h('li', {}, h('span', { class: 'trace-node' }, icon('file-text')), h('div', {}, h('span', { class: 'field-label' }, 'REQUIREMENT'), h('strong', {}, c.title), identity(c.requirement_id, 'Requirement ID'))), h('li', {}, h('span', { class: 'trace-node' }, icon('list-checks')), h('div', {}, h('span', { class: 'field-label' }, 'CRITERION / APPROVED ORACLE'), h('p', {}, c.expected_outcome), h('p', { class: 'small muted' }, c.action), identity(c.criterion_id, 'Criterion ID'))), h('li', {}, h('span', { class: 'trace-node' }, icon('git-branch')), h('div', {}, h('span', { class: 'field-label' }, 'APPROVED SCENARIO' + (c.scenarios.length !== 1 ? 'S' : '')), c.scenarios.length ? c.scenarios.map(s => disclosure(h('span', {}, s.title), h('div', { class: 'stack' }, identity(s.scenario_id, 'Scenario ID'), bullets(s.preconditions), h('ol', { class: 'step-list' }, s.steps.map(step => h('li', {}, step)))))) :
        h('p', { class: 'small muted' }, 'No selected scenario. This baseline criterion remains visible.'))), h('li', {}, h('span', { class: 'trace-node' }, icon('terminal')), h('div', {}, h('span', { class: 'field-label' }, 'TEST → OBSERVATION'), tests.length ? tests.map(({ test }) => h('div', { class: 'trace-test' }, link(h('span', { class: 'inline' }, badge(test.outcome), test.title), 'tests/' + test.test_id), disclosure(test.observations.length + ' recorded request projections', h('div', { class: 'stack' }, test.observations.map(o => h('div', {}, h('p', { class: 'small muted' }, o.method + ' · actor ' + o.actor.toUpperCase() + ' · HTTP ' + o.status), assertions(o.checks))))))) :
        h('p', { class: 'small muted' }, c.status === 'HOLD' ? 'Manual design is on HOLD. No automated result is counted as passed.' : c.status === 'deferred' ? 'Outside the selected automation scope. No test or pass is invented.' : 'No verified automated result.')))), disclosure('Original source evidence', h('div', { class: 'stack' }, c.sources.map(s => h('div', { class: 'source-evidence' }, h('p', {}, s.excerpt), h('code', { class: 'wrap' }, s.reference), identities([['Evidence', s.evidence_id], ['Content digest', s.content_digest]], 'Source identity'))))), identities([['Requirement', c.requirement_id], ['Criterion', c.criterion_id], ['Baseline', ctx.data.project.baseline_digest]], 'Exact trace identities'));
}
export function traceability(ctx: ViewContext): HTMLElement[] {
    const { data, filters } = ctx;
    const selected = data.criteria.find(c => c.criterion_id === ctx.selected);
    const list = h('div', {}), count = h('span', { class: 'small muted', role: 'status' });
    function draw(): void {
        const q = (filters.get('criterion-search') ?? '').toLowerCase(), status = filters.get('criterion-status') ?? 'all';
        const rows = data.criteria.filter(c => (status === 'all' || c.status === status) && [c.title, c.criterion_id, c.requirement_id, c.expected_outcome, ...c.scenarios.map(s => s.title)].join(' ').toLowerCase().includes(q));
        count.textContent = rows.length + ' / ' + data.criteria.length + ' criteria';
        list.replaceChildren(rows.length ? h('div', { class: 'criterion-list' }, rows.map((c, i) => link(h('span', { class: 'criterion-list-row' }, h('span', { class: 'status-symbol ' + c.status }, icon(c.status === 'passed' ? 'circle-check' : c.status === 'HOLD' ? 'triangle-alert' : 'circle-minus')), h('span', { class: 'criterion-title' }, h('strong', {}, c.title), h('span', { class: 'small muted' }, c.scenarios.length + ' scenarios · ' + c.test_ids.length + ' tests')), badge(c.status)), 'criterion/' + c.criterion_id, 'criterion-link ' + (c.criterion_id === selected?.criterion_id ? 'selected' : '')))) :
            empty('No matching criteria', 'Try a different requirement, scenario or disposition.'));
    }
    const controls = h('div', { class: 'toolbar' }, searchField('Search traceability', 'Search requirement, scenario or ID…', filters.get('criterion-search') ?? '', v => { filters.set('criterion-search', v); draw(); }), selectField('Coverage disposition', [['all', 'All dispositions'], ...['passed', 'failed', 'not_run', 'skipped', 'HOLD', 'deferred', 'unverified', 'unknown', 'conflicting'].map(v => [v, labels[v]] as [
            string,
            string
        ])], filters.get('criterion-status') ?? 'all', v => { filters.set('criterion-status', v); draw(); }), count);
    draw();
    return [heading('Criteria & coverage', data.project.title, h('span', { class: 'context-label' }, icon('git-branch'), 'Requirement → observation')),
        section('Baseline scope', pad(coverageLedger(data))), controls,
        ...(selected ? [h('div', { class: 'criterion-switcher' }, selectField('Selected criterion', data.criteria.map(c => [c.criterion_id, c.title] as [
                string,
                string
            ]), selected.criterion_id, v => ctx.navigate('criterion/' + v)), link('All criteria', 'coverage', 'text-link small'))] : []),
        h('div', { class: 'trace-workbench ' + (selected ? 'has-inspector' : '') }, section('Approved criteria', list), selected ? criterionInspector(ctx, selected) :
            h('aside', { class: 'trace-intro' }, icon('git-branch'), h('h2', {}, 'Inspect the complete evidence chain'), h('p', {}, 'Select a criterion to see its approved scenarios, mapped tests, observed checks and original source. Manual and deferred criteria remain part of the denominator.')))
    ];
}
