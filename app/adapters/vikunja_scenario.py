"""Source-bound Vikunja business observations for reviewed task/project planning.

This adapter supplies contracts, never AI output, approval, credentials or effects.
The inference must author all selected scenarios through the reusable V2 boundary.
"""
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.scenario_intent import validate_intent_grounding
from app.generation_contracts import GenerationError

REVISION='c934124b88e6ca239377ca39d32645b64b17e3de'
CRITERIA=dict(identity='7ce42aa7-e3c1-57e1-899e-66a51305f9e5',project='cdbd744b-a0d6-595a-9809-d2edaf0a259e',
    task='72b617f6-e662-5369-acf9-a76ed6533441',authorization='e9fbf8c0-6ed9-5083-8756-f1d28255eea1',cleanup='ae243c2b-348b-51c1-98ae-9175679d65b2')


def grounding(baseline,approval_sequence):
    if set(c.criterion_id for c in baseline.criteria)!=set(CRITERIA.values()) or approval_sequence<1:
        raise GenerationError('VIKUNJA_SCOPE_MISMATCH')
    if any(REVISION not in s.reference for s in baseline.sources):raise GenerationError('VIKUNJA_SOURCE_MISMATCH')
    bindings=[]
    for actor in ('a','b'):
        bindings.extend([dict(key=actor+'_username',kind='value',actor=actor,initial=True,purpose='identity'),
            dict(key=actor+'_password',kind='credential',actor=actor,initial=True),
            dict(key=actor+'_session',kind='session',actor=actor,initial=False,capture_path='token')])
    bindings.extend([dict(key=key,kind='value',actor=None,initial=True,purpose=purpose) for key,purpose in
        [('project_title','project_title'),('task_title','task_title'),('changed_title','changed_title'),('root_parent_id','root_parent_id')]])
    bindings.extend([dict(key=key,kind='resource',actor='a',initial=False,capture_path='id') for key in ('project_id','task_id')])
    field=lambda path,kind='value',purpose=None:dict(path=path,required=True,kind=kind,purpose=purpose)
    spec=[('login','POST','/api/v1/login','none','authenticate',[field('username',purpose='identity'),field('password','credential')],{'200':['token']}),
        ('identity','GET','/api/v1/user','token','read',[],{'200':['username','id']}),
        ('create_project','PUT','/api/v1/projects','token','create',[field('title',purpose='project_title')],{'201':['id','title','parent_project_id']}),
        ('create_task','PUT','/api/v1/projects/{resource}/tasks','token','create',[field('title',purpose='task_title')],{'201':['id','title','project_id']}),
        ('read_task','GET','/api/v1/tasks/{resource}','token','read',[],{'200':['id','title','project_id'],'404':[]}),
        ('update_task','POST','/api/v1/tasks/{resource}','token','update',[field('title',purpose='changed_title')],{'403':[]}),
        ('delete_task','DELETE','/api/v1/tasks/{resource}','token','delete',[],{'200':[]}),
        ('delete_project','DELETE','/api/v1/projects/{resource}','token','delete',[],{'200':[]})]
    operations=[dict(key=key,method=method,route=route,authentication=auth,effect=effect,fields=fields,response_paths=paths,
        source='Pinned Vikunja '+REVISION+' selected API and rights/handler source') for key,method,route,auth,effect,fields,paths in spec]
    requests=[];oracles=[];obligations=[]
    check=lambda path,operator,value=None:dict(path=path,operator=operator,value=value)
    def interaction(key,criterion,operation,actor,resource,status,checks,payload=None,saves=None,owner='a'):
        requests.append(dict(key=key,operation=operation,actor=actor,session=None if operation=='login' else actor+'_session',
            resource=resource,payload=payload or {},saves=saves or {},source='Exact source-reviewed mechanical binding'))
        oracle=dict(key=key+'_observation',criterion_id=CRITERIA[criterion],operation=operation,actor=actor,resource_owner=owner if resource else None,
            status=status,checks=checks,source='Exact approved M0 expectation; positive IDs and retained state are disclosed reviewed test invariants')
        oracles.append(oracle)
        return {k:oracle[k] for k in ('operation','actor','resource_owner','status','checks')}
    for actor in ('a','b'):
        sequence=[interaction('login_'+actor,'identity','login',actor,None,200,[check('token','nonempty')],
            dict(username='$'+actor+'_username',password='$'+actor+'_password'),{actor+'_session':'token'}),
            interaction('identity_'+actor,'identity','identity',actor,None,200,[check('username','eq','$'+actor+'_username')])]
        obligations.append(dict(key='identity_'+actor,criterion_id=CRITERIA['identity'],evidence='api',sequence=sequence))
    sequence=[interaction('create_project','project','create_project','a',None,201,
        [check('id','positive_integer'),check('title','eq','$project_title'),check('parent_project_id','eq','$root_parent_id')],
        dict(title='$project_title'),{'project_id':'id'})]
    obligations.append(dict(key='private_root_project',criterion_id=CRITERIA['project'],evidence='api',sequence=sequence))
    sequence=[interaction('create_task','task','create_task','a','project_id',201,
        [check('id','positive_integer'),check('title','eq','$task_title'),check('project_id','eq','$project_id')],
        dict(title='$task_title'),{'task_id':'id'},owner=None),
        interaction('read_created_task','task','read_task','a','task_id',200,
        [check('id','eq','$task_id'),check('project_id','eq','$project_id'),check('title','eq','$task_title')])]
    obligations.append(dict(key='created_task_relationship',criterion_id=CRITERIA['task'],evidence='api',sequence=sequence))
    sequence=[interaction('deny_rename','authorization','update_task','b','task_id',403,[],dict(title='$changed_title')),
        interaction('owner_reread','authorization','read_task','a','task_id',200,
        [check('id','eq','$task_id'),check('project_id','eq','$project_id'),check('title','eq','$task_title')])]
    obligations.append(dict(key='denied_rename_retains_owned_task',criterion_id=CRITERIA['authorization'],evidence='api',sequence=sequence))
    sequence=[interaction('owner_delete_task','cleanup','delete_task','a','task_id',200,[]),
        interaction('owner_read_absent','cleanup','read_task','a','task_id',404,[]),
        interaction('owner_delete_project','cleanup','delete_project','a','project_id',200,[],owner=None)]
    obligations.append(dict(key='ordered_owner_cleanup',criterion_id=CRITERIA['cleanup'],evidence='api',sequence=sequence))
    value=dict(schema_version=1,project_id=baseline.project_id,baseline_digest=baseline.digest,
        selected_criterion_ids=sorted(CRITERIA.values()),unselected_criterion_ids=[],design_profile='intent_binding_v1',
        source_references=[s.reference for s in baseline.sources],
        application_facts=['Pinned Vikunja v0.24.6; flat API, Bearer tokens, positive integer project/task IDs.',
            'A owns a private nonarchived root project (parent_project_id=0); distinct B has no user/team/link share.',
            'Task update delegates to project write rights. False CanUpdate is HTTP403 before Update; no numeric code or error shape is assumed.',
            'Only owner A performs retained-state reread in this private project; do not substitute unrelated B.',
            'Retained task ID, project ID and original title, positive created IDs and no uncertain cleanup are explicitly approved M0 test invariants.'],
        sanitized_observations=[],selection=dict(schema_version=1,project_id=baseline.project_id,baseline_digest=baseline.digest,
            baseline_approval_sequence=approval_sequence,source_revision_digest=proposal_digest(proposal_bytes({s.evidence_id:s.content_digest for s in baseline.sources})),
            criteria=[dict(criterion_id=c,scope='selected',handling='automated',rationale='Five actually reviewed Vikunja API criteria; no inherited RealWorld scope') for c in sorted(CRITERIA.values())]),
        bindings=bindings,operations=operations,obligations=obligations,request_bindings=requests,oracle_bindings=oracles,manual_bindings=[],
        case_types={c:['negative' if k=='authorization' else 'positive'] for k,c in CRITERIA.items()})
    validated,_=validate_intent_grounding(value,baseline)
    return dict(profile='source_grounded_dependencies_v2',grounding=validated.model_dump(mode='json'))


def paired_reference_grounding(baseline, approval_sequence):
    """Use one spelling for each explicitly paired observation's two handles.

    This changes catalog labels before a new task is reviewed. Historical tasks
    keep their original catalogs and rejected outputs; no output is repaired.
    Oracle values, obligations, actors and compiler acceptance rules are identical.
    """
    value = grounding(baseline, approval_sequence)
    requests = {row['key'] for row in value['grounding']['request_bindings']}
    for oracle in value['grounding']['oracle_bindings']:
        key = oracle['key'].removesuffix('_observation')
        if key not in requests or oracle['key'] != key + '_observation':
            raise GenerationError('VIKUNJA_REFERENCE_PAIR_MISMATCH')
        oracle['key'] = key
    validate_intent_grounding(value['grounding'], baseline)
    return value
