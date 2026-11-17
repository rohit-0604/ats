"""State-bound Playwright locator witnesses and escaped, script-free inspection."""
from __future__ import annotations

import html
import json
import re

from app.browser_discovery_contracts import LocatorRecipeV1


def redact(value: str, limit: int = 4096) -> str:
    value = re.sub(r'((?:https?://[^\s"<>?]+|/[A-Za-z0-9_./~-]+)\?)[^\s<>"\']+', r'\1[QUERY REDACTED]', value)
    value = re.sub(r'(?i)\b(Bearer|Token)\s+\S+|\b(?:password|secret|api[_-]?key|session|cookie|token)\s*[:=]\s*[^\s<>"\']+', '[REDACTED]', value)
    value = re.sub(r'\b(?:gsk_|sk-or-v1-|sk-)[A-Za-z0-9_-]{12,}', '[REDACTED]', value)
    value = re.sub(r'[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '[EMAIL]', value)
    value = re.sub(r'(?m)^([ \t]*- (?:textbox|searchbox|spinbutton)(?: "(?:[^"\\]|\\.)*")?):.*$', r'\1: [VALUE OMITTED]', value)
    return value[:limit]


def recipe_locator(page, recipe):
    recipe = LocatorRecipeV1.model_validate(recipe)
    scope = page.get_by_test_id(recipe.scope_test_id) if recipe.scope_test_id else page
    if recipe.strategy == 'role':
        return scope.get_by_role(recipe.role, name=recipe.value, exact=True)
    if recipe.strategy == 'label':
        return scope.get_by_label(recipe.value, exact=True)
    return scope.get_by_test_id(recipe.value)


def recipe_code(recipe):
    recipe = LocatorRecipeV1.model_validate(recipe)
    q = lambda s: json.dumps(s, ensure_ascii=True)
    prefix = 'page' + (f'.get_by_test_id({q(recipe.scope_test_id)})' if recipe.scope_test_id else '')
    if recipe.strategy == 'role':
        return prefix + f'.get_by_role({q(recipe.role)}, name={q(recipe.value)}, exact=True)'
    if recipe.strategy == 'label':
        return prefix + f'.get_by_label({q(recipe.value)}, exact=True)'
    return prefix + f'.get_by_test_id({q(recipe.value)})'


def check_binding(page, recipe, target):
    """No first/nth tie breaker. Two counts AND identity against the observed node."""
    loc = recipe_locator(page, recipe)
    count = loc.count()
    if count != 1:
        return dict(status='missing' if count == 0 else 'ambiguous', count=count, same_node=False)
    bound = loc.evaluate('(el, observed) => el === observed && el.isConnected', target, timeout=1000)
    visible = loc.is_visible()
    count2 = loc.count()
    bound2 = count2 == 1 and loc.evaluate('(el, observed) => el === observed && el.isConnected', target, timeout=1000)
    return dict(status='verified' if bound and bound2 and visible else 'unstable_or_wrong_binding',
                count=count2, same_node=bool(bound and bound2 and visible))


DOM_FACTS = """el => ({tag:el.tagName.toLowerCase(), role:el.getAttribute('role'),
 test_id:el.getAttribute('data-testid'), aria_label:el.getAttribute('aria-label'),
 label:el.labels?.length === 1 ? el.labels[0].textContent.trim() : null,
 text:el.innerText?.trim().slice(0,160)||null, type:el.getAttribute('type'),
 href:el.tagName==='A'?el.getAttribute('href'):null,
 scope:el.parentElement?.closest('[data-testid]')?.getAttribute('data-testid')||null})"""


def observe_elements(page, limit, remaining):
    # Enumeration is for observing nodes, never for selecting an ambiguous action.
    elements = page.locator('a[href],button,input,select,textarea,[role],[contenteditable="true"]').all()
    result = []; links = []
    for observed in elements:
        remaining()
        if not observed.is_visible():
            continue
        if len(result) >= limit:
            return result, links, True
        try:
            target = observed.element_handle(timeout=1000)
            facts = target.evaluate(DOM_FACTS)
            # No input values, HTML, handlers or credentials enter the evidence.
            if facts['type'] == 'password':
                snapshot = '[authentication field omitted]'
                names = []; role = None
            else:
                # Public Playwright accessibility snapshot, not a guessed accname algorithm.
                snapshot = observed.aria_snapshot(timeout=1000)
                role_match = re.match(r'- ([a-z]+)(?: "((?:[^"\\]|\\.)*)")?', snapshot)
                role = role_match.group(1) if role_match else facts['role']
                name = None
                if role_match and role_match.group(2):
                    try:
                        name = json.loads('"' + role_match.group(2) + '"')
                    except ValueError:
                        name = None
                names = [name] if name else []
            recipes = []
            if role and names:
                recipes.append(dict(strategy='role', value=names[0], role=role))
            for label in dict.fromkeys(x for x in (facts['label'], facts['aria_label']) if x):
                if facts['tag'] in ('input', 'select', 'textarea'):
                    recipes.append(dict(strategy='label', value=label))
            if facts['test_id']:
                recipes.append(dict(strategy='test_id', value=facts['test_id']))
            candidates = []
            for recipe in recipes[:4]:
                if len(recipe['value']) > 160 or redact(recipe['value']) != recipe['value']:
                    continue
                checked = check_binding(page, recipe, target)
                candidates.append(dict(recipe=recipe, playwright=recipe_code(recipe), **checked))
                if checked['status'] == 'ambiguous' and facts['scope']:
                    scoped = dict(recipe, scope_test_id=facts['scope'])
                    if redact(facts['scope']) == facts['scope'] and len(facts['scope']) <= 160:
                        candidates.append(dict(recipe=scoped, playwright=recipe_code(scoped), **check_binding(page, scoped, target)))
            verified = any(c['status'] == 'verified' for c in candidates)
            element_id = f'e{len(result)+1}'
            exported = {k: redact(v, 256) if isinstance(v, str) else v for k, v in facts.items()}
            # Query/fragment, href credentials and foreign hostnames never exported.
            exported['href'] = None
            result.append(dict(element_id=element_id, tag=facts['tag'], accessible_snapshot=redact(snapshot),
                dom=exported, candidates=candidates, verified=verified,
                unresolved_reason=None if verified else ('ambiguous_candidates' if candidates else 'no_semantic_candidate'),
                stability='same_node_two_checks_only' if verified else 'unresolved'))
            if facts['tag'] == 'a' and facts['href']:
                links.append(dict(element_id=element_id, href=facts['href'], target=target,
                    recipe=next((c['recipe'] for c in candidates if c['status']=='verified'), None)))
        except Exception:
            result.append(dict(element_id=f'e{len(result)+1}', tag='unknown', accessible_snapshot='', dom={},
                candidates=[], verified=False, unresolved_reason='detached_or_unstable_during_observation', stability='unresolved'))
    return result, links, False


def render_report(result):
    esc = lambda x: html.escape(str(x), quote=True)
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;unsafe-inline&#39;">',
             '<title>ATS URL discovery evidence</title><style>body{font:16px system-ui;max-width:1200px;margin:32px auto;padding:16px;color:#172033}table{border-collapse:collapse;width:100%;margin:16px 0}td,th{border:1px solid #cbd5e1;padding:8px;text-align:left;vertical-align:top}pre,code{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer}small{color:#475569}</style>',
             '<h1>ATS URL discovery evidence</h1>',
             '<p>Observed behavior only. No business requirements or test authority inferred. Locator proof is limited to the named state and two immediate identity checks.</p>',
             f'<p>Run {esc(result["run_id"])} · {esc(result["status"])} · packet <code>{esc(result["packet_digest"])}</code></p>',
             f'<pre>{esc(json.dumps(result["counts"], indent=2))}</pre><h2>Navigation and state graph</h2><table><tr><th>Source</th><th>Destination</th><th>Observation</th></tr>']
    for edge in result['edges']:
        parts.append(f'<tr><td>{esc(edge.get("from"))}</td><td>{esc(edge.get("to"))}</td><td>{esc(edge.get("status"))} {esc(edge.get("transition", ""))}</td></tr>')
    parts.append('</table><h2>Observed states and locator inventory</h2>')
    for state in result['states']:
        parts.append(f'<section><h3>{esc(state["state_id"])} · {esc(state["url"])} · {esc(state["title"])}</h3><small>{esc(state["observed_at"])} · {esc(state["fingerprint"])} · {esc(state["stability"])}</small><details><summary>Accessibility evidence</summary><pre>{esc(state["accessibility"])}</pre></details><table><tr><th>Observed element</th><th>Locator candidates and actual proof</th><th>Disposition</th></tr>')
        for el in state['elements']:
            candidates = '\n'.join(f'{c["playwright"]} => {c["status"]}, count={c["count"]}, same_node={c["same_node"]}' for c in el['candidates']) or 'No safe semantic candidate'
            parts.append(f'<tr><td>{esc(el["element_id"])} · {esc(el["tag"])}<pre>{esc(el["accessible_snapshot"])}</pre></td><td><pre>{esc(candidates)}</pre></td><td>{esc("verified in state" if el["verified"] else el["unresolved_reason"])}</td></tr>')
        parts.append('</table></section>')
    parts.append('<h2>Blocked and unknown areas</h2><ul>' + ''.join(f'<li>{esc(v)}</li>' for v in result['unknowns']) + '</ul><h2>Network metadata</h2><pre>' + esc(json.dumps(result['network'], indent=2)) + '</pre><p>No request/response bodies, headers, input values, cookies or storage state exported. Traffic is partial observation, not API discovery. This is not a browser test, accessibility audit, stable locator guarantee or production worker qualification.</p></html>')
    return ''.join(parts).encode('utf-8')
