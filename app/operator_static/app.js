import { validSnapshot, allTests, allCases, caseNames } from './models.js';
import { h, icon, button, announce, notice, heading, empty } from './ui.js';
import { project } from './project.js';
import { executionHistory, executionDetail } from './executions.js';
import { traceability } from './traceability.js';
import { investigations, diagnosis, repair } from './investigations.js';
import { reviews } from './reviews.js';
const main = document.querySelector('#main');
const refreshButton = document.querySelector('#refresh');
const dialog = document.querySelector('#command-search');
const commandInput = document.querySelector('#command-input');
const commandResults = document.querySelector('#command-results');
const filters = new Map();
let data;
let request = 0;
let controller;
let lastFocus = null;
const sections = { overview: 'Project', runs: 'Executions', run: 'Executions', tests: 'Executions', coverage: 'Traceability', criterion: 'Traceability', failures: 'Investigations', diagnosis: 'Investigations', repair: 'Investigations', reviews: 'Reviews' };
function route() { return location.hash.replace(/^#\/?/, '').split('/').filter(Boolean); }
function navigate(value) { location.hash = '/' + value; }
function render(focus = false) {
    if (!data)
        return;
    const [view = 'overview', selected, nested] = route();
    const ctx = { data, selected, nested, filters, navigate };
    let content;
    try {
        content = view === 'overview' ? project(ctx) : view === 'runs' ? executionHistory(ctx) : view === 'run' ? executionDetail(ctx) : view === 'tests' ? executionDetail(ctx, true)
            : ['coverage', 'criterion'].includes(view) ? traceability(ctx) : view === 'failures' ? investigations(ctx) : view === 'diagnosis' ? diagnosis(ctx) : view === 'repair' ? repair(ctx) : view === 'reviews' ? reviews(ctx)
                : [heading('View unavailable', data.project.title), empty('Unknown workspace view', 'Choose a section in the project navigation.')];
    }
    catch {
        main.replaceChildren(heading('View unavailable', 'Project inspection'), notice('Presentation data could not be read', 'Refresh to verify the project again. No cached successful result is shown.', 'fail'));
        announce('This view is unavailable. Refresh to verify the project.');
        return;
    }
    const errors = data.errors.length ? notice('Some evidence is unavailable', data.errors.map(e => e.message + ' (' + e.code + ')').join(' '), 'warn') : null;
    main.replaceChildren(...(errors ? [errors, ...content] : content));
    main.removeAttribute('aria-busy');
    const section = sections[view] ?? 'Unknown view';
    for (const a of document.querySelectorAll('nav [data-section]')) {
        if (a.dataset.section === section)
            a.setAttribute('aria-current', 'page');
        else
            a.removeAttribute('aria-current');
    }
    document.querySelector('#project-name').textContent = data.project.title;
    document.querySelector('#breadcrumb').replaceChildren(h('span', { class: 'breadcrumb-project' }, data.project.title), icon('chevron-right'), h('span', {}, section));
    document.title = 'ATS · ' + section;
    if (focus) {
        main.focus({ preventScroll: true });
        window.scrollTo({ top: 0 });
    }
}
async function refresh() {
    const current = ++request;
    controller?.abort();
    controller = new AbortController();
    refreshButton.disabled = true;
    refreshButton.replaceChildren(icon('refresh-cw'), h('span', {}, 'Verifying…'));
    main.setAttribute('aria-busy', 'true');
    main.replaceChildren(h('div', { class: 'loading', role: 'status' }, icon('scan-line'), h('strong', {}, 'Verifying project evidence'), h('p', {}, 'Reading the project, recorded decisions and retained observations.')));
    try {
        const response = await fetch('/api/snapshot', { credentials: 'same-origin', cache: 'no-store', signal: controller.signal });
        if (!response.ok)
            throw new Error('unavailable');
        const value = await response.json();
        if (!validSnapshot(value))
            throw new Error('invalid');
        if (current !== request)
            return;
        data = value;
        render();
        announce('Project refreshed. ' + value.criteria.length + ' criteria verified.');
        document.querySelector('#refresh-status').textContent = 'Refreshed ' + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
    catch {
        if (current !== request)
            return;
        data = undefined;
        main.removeAttribute('aria-busy');
        main.replaceChildren(heading('Project unavailable', 'Local workspace'), notice('Product state could not be verified', 'The project or its review stores could not be read. No cached success is displayed. Check the local workspace, then refresh.', 'fail'), button([icon('refresh-cw'), 'Try refresh'], () => { void refresh(); }, { class: 'button-link' }));
        document.querySelector('#refresh-status').textContent = 'Refresh failed';
        announce('Project unavailable. Refresh failed.');
    }
    finally {
        if (current === request) {
            refreshButton.disabled = false;
            refreshButton.replaceChildren(icon('refresh-cw'), h('span', {}, 'Refresh'));
        }
    }
}
function searchItems() {
    const fixed = [['Project', 'overview'], ['Executions', 'runs'], ['Traceability', 'coverage'], ['Investigations', 'failures'], ['Reviews', 'reviews']].map(([title, route]) => ({ title, route, context: 'Workspace section', search: title, kind: 'Navigation' }));
    if (!data)
        return fixed;
    return [...fixed,
        ...allTests(data).map(({ test }) => ({ title: test.title, context: 'Recorded test · ' + test.outcome, route: 'tests/' + test.test_id, search: test.test_id + ' ' + test.criterion_id, kind: 'Test' })),
        ...data.criteria.map(c => ({ title: c.title, context: 'Criterion · ' + c.status, route: 'criterion/' + c.criterion_id, search: c.criterion_id + ' ' + c.requirement_id, kind: 'Criterion' })),
        ...allCases(data).map(({ item }) => ({ title: caseNames[item.case] ?? item.case, context: 'Controlled investigation', route: 'diagnosis/' + item.run_id, search: item.run_id + ' ' + item.observation.original_failure, kind: 'Investigation' }))];
}
function drawCommands() {
    const q = commandInput.value.trim().toLowerCase();
    const items = searchItems().filter(i => (i.title + ' ' + i.context + ' ' + i.search).toLowerCase().includes(q)).slice(0, 18);
    commandResults.replaceChildren(...(items.length ? items.map(item => button(h('span', {}, h('strong', {}, item.title), h('span', { class: 'small muted block' }, item.context)), () => { dialog.close(); navigate(item.route); }, { class: 'command-result', 'data-route': item.route })) : [empty('No matching evidence', 'Search a test, criterion, investigation or exact ID.')]));
    document.querySelector('#command-count').textContent = items.length + ' results';
}
function openSearch() { lastFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null; commandInput.value = ''; drawCommands(); dialog.showModal(); commandInput.focus(); }
document.querySelector('#open-search').addEventListener('click', openSearch);
document.querySelector('#close-search').addEventListener('click', () => dialog.close());
commandInput.addEventListener('input', drawCommands);
dialog.addEventListener('close', () => lastFocus?.focus());
dialog.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        event.preventDefault();
        dialog.close();
        return;
    }
    if (event.key === 'Tab') {
        const controls = Array.from(dialog.querySelectorAll('button:not(:disabled),input,a[href],select,[tabindex="0"]'));
        const first = controls[0], last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last?.focus();
        }
        else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first?.focus();
        }
    }
    const items = Array.from(commandResults.querySelectorAll('button'));
    const at = items.indexOf(document.activeElement);
    if (event.key === 'ArrowDown') {
        event.preventDefault();
        items[(at + 1) % items.length]?.focus();
    }
    if (event.key === 'ArrowUp') {
        event.preventDefault();
        if (at <= 0)
            commandInput.focus();
        else
            items[at - 1]?.focus();
    }
    if (event.key === 'Enter' && document.activeElement === commandInput) {
        event.preventDefault();
        items[0]?.click();
    }
});
document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        if (!dialog.open)
            openSearch();
        else
            dialog.close();
    }
});
refreshButton.addEventListener('click', () => { void refresh(); });
window.addEventListener('hashchange', () => render(true));
void refresh();
