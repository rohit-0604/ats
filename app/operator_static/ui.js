import { labels } from './models.js';
export function h(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
        if (value === null || value === undefined || value === false)
            continue;
        node.setAttribute(key, value === true ? '' : String(value));
    }
    function append(child) {
        if (Array.isArray(child)) {
            child.forEach(append);
            return;
        }
        if (child === null || child === undefined || child === false)
            return;
        node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    children.forEach(append);
    return node;
}
export function icon(name) { return h('span', { class: 'icon icon-' + name, 'aria-hidden': 'true' }); }
export function link(label, route, cls = '') { return h('a', { href: '#/' + route, class: cls }, label); }
export function button(label, action, attrs = {}) {
    const b = h('button', { type: 'button', ...attrs }, label);
    b.addEventListener('click', action);
    return b;
}
export function tone(status) {
    return ['passed', 'approved', 'finished', 'no_failure_observed'].includes(status) ? 'pass'
        : ['failed', 'rejected', 'timed_out', 'error', 'application_defect', 'automation_defect'].includes(status) ? 'fail'
            : ['HOLD', 'blocked', 'pending', 'environment_failure', 'unknown', 'revoked'].includes(status) ? 'warn' : 'neutral';
}
export function statusIcon(status) {
    return tone(status) === 'pass' ? 'circle-check' : tone(status) === 'fail' ? 'circle-x' : tone(status) === 'warn' ? 'triangle-alert' : 'circle-minus';
}
export function badge(status, label) { return h('span', { class: 'badge ' + tone(status) }, icon(statusIcon(status)), label ?? labels[status] ?? status); }
export function short(value, length = 10) { return value ? value.replace(/^sha256:/, '').slice(0, length) : 'Unavailable'; }
export function duration(value) { return typeof value === 'number' ? (value / 1000).toFixed(3) + ' s' : 'Not observed'; }
export function valueText(value) { return value === null ? 'null' : value === undefined ? 'Not observed' : String(value); }
export function announce(message) {
    const node = document.querySelector('#announcer');
    if (node)
        node.textContent = message;
}
export function copyValue(value, label) {
    const b = button(icon('copy'), () => {
        void (async () => {
            try {
                await navigator.clipboard.writeText(value);
                b.replaceChildren(icon('check'));
                b.dataset.copied = 'true';
                announce(label + ' copied.');
            }
            catch {
                announce('Clipboard unavailable. Expand the identity to select its exact text.');
            }
        })();
    }, { class: 'icon-button copy-button', 'aria-label': 'Copy ' + label, title: 'Copy ' + label });
    return b;
}
export function identity(value, label) {
    if (!value)
        return h('span', { class: 'muted' }, 'Not recorded');
    return h('span', { class: 'identity' }, h('code', { title: value }, short(value)), copyValue(value, label));
}
export function identities(items, title = 'Technical identities') {
    return disclosure(title, h('dl', { class: 'identity-grid' }, items.flatMap(([label, value]) => [
        h('dt', {}, label), h('dd', {}, value ? h('span', { class: 'exact-identity' }, h('code', {}, value), copyValue(value, label)) : h('span', { class: 'muted' }, 'Not recorded'))
    ])));
}
export function disclosure(title, content, open = false) { return h('details', { class: 'disclosure', open }, h('summary', {}, icon('chevron-right'), title), h('div', { class: 'disclosure-content' }, content)); }
export function section(title, content, action, cls = '') { return h('section', { class: 'surface ' + cls }, h('div', { class: 'section-head' }, h('h2', {}, title), action), content); }
export function pad(...children) { return h('div', { class: 'pad' }, children); }
export function heading(title, context, action) { return h('div', { class: 'page-heading' }, h('div', {}, h('p', { class: 'eyebrow' }, context), h('h1', {}, title)), action); }
export function empty(title, message, name = 'search') { return h('div', { class: 'empty' }, icon(name), h('h3', {}, title), h('p', {}, message)); }
export function notice(title, message, state = 'neutral') { return h('div', { class: 'notice ' + state, role: state === 'fail' ? 'alert' : undefined }, icon(state === 'fail' ? 'triangle-alert' : 'shield-check'), h('div', {}, h('strong', {}, title), h('p', {}, message))); }
export function bullets(items) { return h('ul', { class: 'plain-list' }, items.map(s => h('li', {}, s))); }
export function field(label, value) { return h('div', { class: 'field' }, h('span', { class: 'field-label' }, label), h('span', { class: 'field-value' }, value)); }
export function metadata(items) { return h('div', { class: 'metadata' }, items.map(([label, value]) => field(label, value))); }
export function longValue(value) {
    const s = valueText(value);
    return s.length > 55 ? disclosure(h('code', {}, s.slice(0, 38) + '…'), h('code', { class: 'wrap' }, s)) : h('code', { class: 'wrap' }, s);
}
export function assertions(values, title = 'Assertion evidence') {
    if (!values.length)
        return empty('No application assertions', 'The operation did not produce business-assertion evidence.', 'circle-help');
    return h('div', { class: 'assertions', 'aria-label': title }, h('div', { class: 'assertion-head', 'aria-hidden': 'true' }, ['Assertion / approved operator', 'Expected', 'Observed', 'Result'].map(s => h('span', {}, s))), values.map(c => h('div', { class: 'assertion-row' }, h('div', { class: 'assertion-name' }, h('code', {}, c.name), h('span', { class: 'muted small' }, c.operator)), h('div', { 'data-label': 'Expected' }, longValue(c.expected)), h('div', { 'data-label': 'Observed' }, longValue(c.observed)), h('div', { 'data-label': 'Result' }, badge(c.passed ? 'passed' : 'failed')))));
}
export function compareAssertions(observation, control, observedLabel, controlLabel) {
    if (!observation.checks.length)
        return empty('No business assertion was observed', 'Target availability failed before an application assertion. This does not establish an application defect.', 'triangle-alert');
    return h('div', { class: 'comparison' }, h('div', { class: 'comparison-head', 'aria-hidden': 'true' }, ['Assertion / approved expectation', observedLabel, controlLabel].map(s => h('span', {}, s))), observation.checks.map(c => {
        const other = control?.checks.find(other => other.name === c.name && other.operator === c.operator);
        return h('div', { class: 'comparison-row' }, h('div', { class: 'comparison-oracle' }, h('code', {}, c.name), h('span', { class: 'operator' }, c.operator), longValue(c.expected)), h('div', { 'data-label': observedLabel, class: c.passed ? 'cell-pass' : 'cell-fail' }, longValue(c.observed), badge(c.passed ? 'passed' : 'failed')), h('div', { 'data-label': controlLabel, class: other?.passed ? 'cell-pass' : '' }, other ? h('div', {}, longValue(other.observed), badge(other.passed ? 'passed' : 'failed'), other.expected !== c.expected ? disclosure('Control’s own bound expectation', longValue(other.expected)) : null) : h('span', { class: 'muted' }, 'No paired observation')));
    }));
}
export function dataTable(headings, rows, label) {
    return h('div', { class: 'table-region', tabindex: 0, 'aria-label': label }, h('table', {}, h('caption', { class: 'sr-only' }, label), h('thead', {}, h('tr', {}, headings.map(s => h('th', { scope: 'col' }, s)))), h('tbody', {}, rows.map(row => h('tr', {}, row.map((v, i) => h('td', { 'data-label': headings[i] }, v)))))));
}
export function searchField(label, placeholder, value, change) {
    const input = h('input', { type: 'search', 'aria-label': label, placeholder, value });
    input.addEventListener('input', () => change(input.value));
    return h('label', { class: 'search-field' }, icon('search'), input);
}
export function selectField(label, options, value, change) {
    const select = h('select', { 'aria-label': label }, options.map(([id, name]) => h('option', { value: id, selected: id === value }, name)));
    select.addEventListener('change', () => change(select.value));
    return h('label', { class: 'select-field' }, h('span', { class: 'sr-only' }, label), select);
}
export function missing(title) { return [heading(title + ' unavailable', 'Verified project data'), notice('Unknown identity', 'This selection is not in the verified project. No file path, URL or execution permission is resolved.', 'fail'), link('Return to project', 'overview', 'text-link')]; }
