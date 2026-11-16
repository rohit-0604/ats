"""V2 mechanical dependency resolution over exact reviewed intent bindings.

Only edges between existing scenarios are inferred. Actions, observations,
assertions, actors, resources and source authority remain authored/reviewed data.
"""
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.generation_contracts import GenerationError


def compile_intent_dependencies(value,baseline,grounding):
    from app.core.scenario_intent import ScenarioIntentProposalV1,validate_intent_grounding,compile_intent
    g,_=validate_intent_grounding(grounding,baseline)
    original=ScenarioIntentProposalV1.model_validate(value)
    resolved=original.model_dump(mode='json');rows=resolved['scenarios']
    by_key={s['scenario_key']:s for s in rows}
    if len(by_key)!=len(rows):raise GenerationError('INTENT_DEPENDENCY_AMBIGUOUS')
    requests={r.key:r for r in g.request_bindings};oracles={o.key:o for o in g.oracle_bindings}
    operations={o.key:o for o in g.operations}
    initial={b.key for b in g.bindings if b.initial};producers={};inferred={}
    for row in rows:
        for n,action in enumerate(row['actions']):
            request=requests.get(action['request'])
            if request is None:raise GenerationError('INTENT_UNKNOWN_BINDING')
            for alias in request.saves:
                if alias in producers:raise GenerationError('INTENT_DEPENDENCY_AMBIGUOUS')
                producers[alias]=(row['scenario_key'],n)

    def ancestors(key):
        cache={}
        def visit(current,trail=()):
            if current in trail:raise GenerationError('INTENT_DEPENDENCY_CYCLE')
            if current in cache:return cache[current]
            found=set()
            for before in by_key[current]['after']:
                if before not in by_key:raise GenerationError('INTENT_DEPENDENCY_UNKNOWN_REFERENCE')
                found.add(before);found.update(visit(before,(*trail,current)))
            cache[current]=found
            return found
        return visit(key)

    def edge(key,before):
        if before in ancestors(key):return
        by_key[key]['after'].append(before)
        ancestors(key)  # Never repair a cycle by dropping an authored constraint.
        inferred.setdefault(key,[]).append(before)

    for key in by_key:ancestors(key)
    for row in rows:
        key=row['scenario_key'];available=set(initial)
        needed=[]
        for action in row['actions']:
            request=requests[action['request']]
            needed.extend(alias for alias in (request.session,request.resource) if alias and alias not in available)
            # Observations can consume a created identity even when the request
            # has no resource URL (for example login returning that identity).
            oracle=oracles.get(action['oracle'])
            if oracle is not None:
                needed.extend(c.value[1:] for c in oracle.checks
                    if isinstance(c.value,str) and c.value.startswith('$') and c.value[1:] not in available)
            for alias in tuple(needed):
                if alias in available:continue
                producer=producers.get(alias)
                if producer is None or producer[0]==key:raise GenerationError('INTENT_DEPENDENCY_UNRESOLVED')
                edge(key,producer[0])
            needed=[];available.update(request.saves)
        if row['evidence']=='manual':
            for obligation in g.obligations:
                if obligation.criterion_id!=row['criterion_id']:continue
                for alias in obligation.requires:
                    if alias in initial:continue
                    producer=producers.get(alias)
                    if producer is None or producer[0]==key:raise GenerationError('INTENT_DEPENDENCY_UNRESOLVED')
                    edge(key,producer[0])

    for row in rows:
        for action in row['actions']:
            request=requests[action['request']];oracle=oracles.get(action['oracle'])
            if (operations[request.operation].effect!='delete' or oracle is None or not 200<=oracle.status<300):continue
            for consumer in rows:
                if consumer is row:continue
                bindings={b.key:b for b in g.bindings}
                resource=bindings.get(request.resource)
                if consumer['evidence']=='manual' or any(requests[a['request']].resource==request.resource and request.resource is not None
                    or request.resource in requests[a['request']].saves
                    or (resource is not None and resource.purpose=='authentication_identity'
                        and requests[a['request']].session is not None
                        and bindings[requests[a['request']].session].actor==resource.actor)
                    for a in consumer['actions']):
                    edge(row['scenario_key'],consumer['scenario_key'])
    normalized=ScenarioIntentProposalV1.model_validate(resolved)
    # The unchanged V1 compiler still enforces every business observation, exact
    # oracle, ownership relationship, actor, action order and coverage obligation.
    proposal,trace=compile_intent(normalized,baseline,g)
    return proposal,dict(trace,compiler_profile='intent_dependencies_v2',
        original_intent_digest=proposal_digest(proposal_bytes(original)),
        resolved_intent_digest=proposal_digest(proposal_bytes(normalized)),
        inferred_dependencies=inferred,mechanical_dependencies_only=True)
