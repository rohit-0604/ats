"""Pure finite M4 policy. Suggestions never carry authority."""
from app.lifecycle_contracts import UsageV1, LifecycleError, MAX_INTEGER

TERMINAL=frozenset(('completed','partial','failed','cancelled'))
EDGES={
 'ready':frozenset(('running','waiting_review','blocked','cancelling','finalization')),
 'running':frozenset(('ready','waiting_review','blocked','cancelling','finalization')),
 'waiting_review':frozenset(('ready','blocked','cancelling','finalization')),
 'blocked':frozenset(('ready','waiting_review','cancelling','finalization')),
 'cancelling':frozenset(('blocked','finalization')),
 'finalization':TERMINAL,
}


def validate_transition(current,target):
    if target not in EDGES.get(current,()):raise LifecycleError('INVALID_TRANSITION')


def allowed_actions(workflow,status,baseline_bound,plan_bound,package_bound):
    if status!='ready':return ()
    if workflow=='requirements_review':return () if baseline_bound else ('extract',)
    if workflow=='scenarios_review':return () if plan_bound else ('design',)
    if workflow=='package_review':return () if package_bound else ('generate',)
    if workflow=='execution_rehearsal':return ('execute',)
    return ()


def sum_usage(vectors):
    data={k:0 for k in UsageV1.model_fields}
    for vector in vectors:
        for k in data:
            data[k]+=getattr(vector,k)
            if data[k]>MAX_INTEGER:raise LifecycleError('BUDGET_EXHAUSTED')
    return UsageV1(**data)


def available(caps,consumed,held):
    return UsageV1(**{k:max(0,getattr(caps,k)-getattr(consumed,k)-getattr(held,k)) for k in UsageV1.model_fields})


def reserve_vector(caps,consumed,held,requested):
    free=available(caps,consumed,held)
    if any(getattr(requested,k)>getattr(free,k) for k in UsageV1.model_fields):raise LifecycleError('BUDGET_EXHAUSTED')
    return sum_usage((held,requested))


def required_usage(action,retry):
    return UsageV1(model_calls=int(action in ('extract','design','generate')),
        tool_calls=int(action=='execute'),generation_attempts=int(action=='generate'),
        execution_attempts=int(action=='execute'),retry_attempts=int(retry>0))
