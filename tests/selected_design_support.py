"""Independently authored synthetic contract examples, never actual application tests."""
from app.core.generation_proposal import proposal_digest,proposal_bytes


def inputs(base):
    first,other=base.criteria
    selection=dict(schema_version=1,project_id=base.project_id,baseline_digest=base.digest,
        baseline_approval_sequence=1,source_revision_digest='sha256:'+'3'*64,
        criteria=sorted([
            dict(criterion_id=first.criterion_id,scope='selected',handling='automated',rationale='Explicit fixture scope'),
            dict(criterion_id=other.criterion_id,scope='unselected',handling='deferred',rationale='Intentionally outside this campaign')],key=lambda x:x['criterion_id']))
    check=dict(path='item.value',operator='eq',value='$value')
    ground=dict(schema_version=1,project_id=base.project_id,baseline_digest=base.digest,
        selected_criterion_ids=[first.criterion_id],unselected_criterion_ids=[other.criterion_id],
        source_references=['Public fixture contract'],application_facts=['Contract example; not executed business evidence'],
        sanitized_observations=[],design_profile='structured_interactions_v1',selection=selection,
        bindings=[dict(key='value',kind='value',actor=None,initial=True),
            dict(key='session_a',kind='session',actor='a',initial=True),
            dict(key='session_b',kind='session',actor='b',initial=True),
            dict(key='item_id',kind='resource',actor='a',initial=False,capture_path='item.id')],
        operations=[dict(key='create',method='POST',route='/fixture/items',authentication='token',
            fields=[dict(path='item.value',required=True,kind='value')],response_paths={'201':['item.id','item.value']},
            effect='create',source='Independent fixture contract')],
        obligations=[dict(key='create_valid_item',criterion_id=first.criterion_id,evidence='api',
            sequence=[dict(operation='create',actor='a',status=201,resource_owner=None,checks=[check])])])
    proposal=dict(schema_version=1,scenarios=[dict(criterion_id=first.criterion_id,scenario_key='create_item',
        title='Create synthetic item',evidence='api',after=[],steps=[dict(operation='create',actor='a',
            session='session_a',resource=None,payload={'item':{'value':'$value'}},status=201,checks=[check],saves={'item_id':'item.id'})],
        manual_checks=[],unresolved=[],criterion_expected_outcome=first.expected_outcome)],
        dispositions=[dict(criterion_id=first.criterion_id,status='planned',reason=None),
            dict(criterion_id=other.criterion_id,status='unplanned',reason='Intentionally outside campaign')])
    return ground,proposal
