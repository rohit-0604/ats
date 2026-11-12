import { ViewContext, Snapshot, Run, Test, labels, orderedTests, allTests, criterionName } from './models.js';
import { h, heading, section, pad, badge, link, icon, duration, identity, identities, metadata, assertions, disclosure, bullets, dataTable, searchField, selectField, missing, empty, notice, field } from './ui.js';
function results(run: Run): HTMLElement {
    return h('span', { class: 'result-counts' }, run.counts ? Object.entries(run.counts).map(([s, n]) => h('span', { class: n && s === 'passed' ? 'text-pass' : '' }, h('b', {}, n), ' ' + (labels[s] ?? s).toLowerCase())) : 'No native test result');
}
export function executionHistory(ctx: ViewContext): HTMLElement[] {
    const { data, filters } = ctx;
    const content = h('div', {}), count = h('span', { class: 'small muted', role: 'status' });
    function draw(): void {
        const q = (filters.get('runs-search') ?? '').toLowerCase(), status = filters.get('runs-status') ?? 'all';
        const rows = data.runs.filter(r => (status === 'all' || r.execution === status) && [r.run_id, r.package_digest, r.image_digest, r.environment, r.failure ?? ''].join(' ').toLowerCase().includes(q));
        const batches = data.batches.filter(b => (status === 'all' || status === 'experiment') && [b.batch_id, b.evidence_scope, 'controlled experiment'].join(' ').toLowerCase().includes(q));
        count.textContent = (rows.length + batches.length) + ' records';
        content.replaceChildren(rows.length || batches.length ? dataTable(['Execution / evidence family', 'Outcome', 'Results', 'Duration', 'Requests', 'Build / package'], [
            ...rows.map(r => [
                h('div', { class: 'row-primary' }, link(r.counts ? 'Article ownership · API suite' : 'API preflight · blocked attempt', 'run/' + r.run_id), h('span', { class: 'small muted' }, identity(r.run_id, 'Execution ID'), r.counts ? ' · Owned API worker' : ' · No native observations'), h('time', { class: 'small muted', datetime: r.started_at }, 'Admitted ' + r.started_at.replace('T', ' ').replace('Z', ' UTC'))),
                badge(r.execution), results(r), duration(r.elapsed_ms), r.application_requests ?? 'Unknown', h('div', { class: 'stack-small' }, identity(r.image_digest, 'Application image'), identity(r.package_digest, 'Execution package'))
            ]),
            ...batches.map(b => [
                h('div', { class: 'row-primary' }, link('Controlled failure-intelligence batch', 'failures'), h('span', { class: 'small muted' }, identity(b.batch_id, 'Diagnostic batch'), ' · Experimental family'), h('time', { class: 'small muted', datetime: b.started_at }, 'Admitted ' + b.started_at.replace('T', ' ').replace('Z', ' UTC'))),
                badge('neutral', 'Controlled trial'), h('span', {}, b.cases.length + ' recorded cases', h('span', { class: 'small muted block' }, 'Not functional suite counts')), duration(b.elapsed_ms), b.application_requests, h('span', { class: 'small muted' }, 'Inspect case-specific identities')
            ])
        ], 'Execution records') : empty('No matching executions', 'Clear the search or choose another evidence family.'));
    }
    const controls = h('div', { class: 'toolbar' }, searchField('Search executions', 'Search run, build or package…', filters.get('runs-search') ?? '', v => { filters.set('runs-search', v); draw(); }), selectField('Execution status', [['all', 'All records'], ['finished', 'Completed API runs'], ['blocked', 'Blocked attempts'], ['experiment', 'Controlled experiments']], filters.get('runs-status') ?? 'all', v => { filters.set('runs-status', v); draw(); }), count);
    draw();
    return [heading('Execution history', data.project.title), controls, section('Persistent records', content, h('span', { class: 'small muted' }, 'API runs newest first / experiments separate')),
        notice('Evidence families stay separate', 'A completed API run, a blocked preflight and seeded diagnostic experiments are different observations. Functional test counts are not combined with trial cases.')];
}
export function testEvidence(data: Snapshot, run: Run, test: Test): HTMLElement {
    const c = data.criteria.find(c => c.criterion_id === test.criterion_id);
    const body = h('div', { class: 'test-evidence' }, h('div', { class: 'inspector-heading' }, badge(test.outcome), h('h2', {}, test.title), link(criterionName(data, test.criterion_id), 'criterion/' + test.criterion_id, 'text-link small')), h('div', { class: 'oracle' }, h('span', { class: 'field-label' }, 'APPROVED ORACLE'), h('p', {}, test.expected_outcome)), h('div', { class: 'inline-meta' }, h('span', {}, icon('git-branch'), (test.dependencies ?? []).length + ' design predecessors'), h('span', {}, icon('layers'), test.observations.length + ' observed requests'), h('span', {}, icon('shield-check'), 'Host-mirrored checks')), ...test.observations.map((call, i) => {
        const approved = test.approved_steps[i];
        return section(h('span', { class: 'request-title' }, h('span', { class: 'sequence' }, String(call.ordinal).padStart(2, '0')), h('code', {}, call.method), h('span', { class: 'route' }, approved?.route ?? call.path ?? 'Recorded request')), h('div', {}, h('div', { class: 'request-meta' }, field('Actor', call.actor.toUpperCase()), field('HTTP', String(call.status)), field('Transport', duration(call.transport_ms)), field('Response', call.response_bytes === undefined ? 'Not projected' : call.response_bytes + ' bytes')), assertions(call.checks), disclosure('Request bindings & original step', h('div', { class: 'stack' }, metadata([['Resource alias', approved?.resource_binding ?? 'None'], ['Session alias', approved?.session_binding ?? 'None'], ['Actor session verified', call.session_bound ? 'Yes' : 'Not asserted'], ['Approved HTTP', approved?.status ?? 'Unknown']]), h('p', { class: 'small muted' }, 'Public synthetic resource route; credential values are never projected.'), h('code', { class: 'wrap' }, call.path ?? 'Not projected')))), badge(call.checks.every(c => c.passed) ? 'passed' : 'failed'));
    }), !test.observations.length ? empty('No request observed', 'No application assertion is inferred for this test. Inspect the retained run termination and downstream outcomes.', 'circle-help') : null, disclosure('Approved scenario & dependencies', h('div', { class: 'stack' }, h('ol', { class: 'step-list' }, test.approved_steps.map(s => h('li', {}, h('code', {}, s.method + ' ' + s.route), h('span', {}, 'Actor ' + s.actor.toUpperCase() + ' · HTTP ' + s.status), s.checks.map(c => h('code', { class: 'small' }, c.path + ' ' + c.operator + ' ' + String(c.value)))))), test.dependencies?.length ? bullets(test.dependencies.map(d => d.title)) : h('p', { class: 'muted small' }, 'No declared design predecessor.'), h('p', { class: 'small muted' }, 'These are approved design dependencies. Manual predecessors remain on HOLD; the reviewed API package uses a separate fixture partition and does not claim their execution.'))), disclosure('Original assertion source', h('div', { class: 'stack' }, test.assertion_sources.map(s => h('div', {}, h('div', { class: 'source-label' }, icon('file-code-2'), s.path + ' · bytes ' + s.start_byte + '–' + s.end_byte), h('pre', {}, h('code', {}, s.content)))))), identities([['Test', test.test_id], ['Scenario', test.scenario_id], ['Criterion', test.criterion_id], ['Requirement', test.requirement_id], ['Execution', run.run_id], ['Package', run.package_digest]], 'Trace identities'), h('p', { class: 'provenance small' }, icon('shield-check'), 'Owned API worker / local custody verified · inner M3: ', h('code', {}, run.original_m3 ?? 'untrusted_import'), '. No production trust upgrade.'));
    if (c)
        body.dataset.criterion = c.criterion_id;
    return body;
}
export function executionDetail(ctx: ViewContext, fromTest = false): HTMLElement[] {
    const match = fromTest ? allTests(ctx.data).find(v => v.test.test_id === ctx.selected) : undefined;
    const run = match?.run ?? ctx.data.runs.find(r => r.run_id === ctx.selected);
    if (!run)
        return missing(fromTest ? 'Test' : 'Execution');
    const tests = orderedTests(run);
    const selected = match?.test ?? tests.find(t => t.test_id === ctx.nested) ?? tests[0];
    const content = run.counts ? h('div', { class: 'execution-workbench' }, h('aside', { class: 'test-rail', 'aria-label': 'Tests in observed request order' }, h('div', { class: 'rail-heading' }, h('strong', {}, tests.length + ' tests'), h('span', { class: 'small muted' }, 'Observed request order')), tests.map((t, i) => link(h('span', { class: 'test-rail-item' }, h('span', { class: 'sequence' }, String(i + 1).padStart(2, '0')), h('span', {}, h('strong', {}, t.title), h('span', { class: 'small muted' }, 'Request ' + (t.observations[0]?.ordinal ?? 'not observed'))), icon(t.outcome === 'passed' ? 'circle-check' : t.outcome === 'skipped' ? 'circle-minus' : 'circle-x')), 'tests/' + t.test_id, 'test-rail-link ' + (t.test_id === selected?.test_id ? 'selected' : '')))), selected ? testEvidence(ctx.data, run, selected) : empty('No mapped test', 'This result has no native mapped test.')) :
        h('div', { class: 'stack' }, notice('Preflight blocked', run.failure ?? 'No native report was produced.', 'warn'), empty('No native test results', 'The blocked preflight sent ' + (run.application_requests ?? 'an unknown number of') + ' application requests. No business assertion was observed.', 'terminal'));
    return [heading(run.counts ? 'Article ownership · API suite' : 'API preflight · blocked attempt', ctx.data.project.title, badge(run.execution)),
        h('div', { class: 'context-strip' }, metadata([['Run', identity(run.run_id, 'Run ID')], ['Duration', duration(run.elapsed_ms)], ['Requests', run.application_requests ?? 'Unknown'], ['Tests', results(run)]])),
        content,
        identities([['Run', run.run_id], ['Application image', run.image_digest], ['Package', run.package_digest], ['Baseline', run.baseline_digest], ['Plan', run.plan_digest], ['Execution packet', run.packet_digest], ['Report', run.report_digest]], 'Execution identity & provenance'),
        h('p', { class: 'small muted' }, 'Environment profile: ', h('code', {}, run.environment), ' · execution authority is consumed. Missing or skipped downstream tests remain distinct from failures.')];
}
