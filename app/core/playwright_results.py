"""Read the pinned Playwright 1.58.2 JSON report as inert data, never runner code."""
from __future__ import annotations

from collections import Counter, defaultdict
from uuid import UUID

from app.result_contracts import (
    ResultError, ResultBindingV1, TestObservationV1, RunnerIssueV1, DiscrepancyV1,
    EvidenceRefV1, MAX_OBSERVATIONS, MAX_DISCREPANCIES, MAX_ISSUES,
)


def _object(value, allowed, required=()):
    if type(value) is not dict or not set(required) <= set(value):
        raise ResultError('INVALID_INPUT')
    if set(value)-set(allowed):
        raise ResultError('UNSUPPORTED_PROFILE')
    return value


def _array(value):
    if type(value) not in (list, tuple):
        raise ResultError('INVALID_INPUT')
    return value


def _text(value):
    if type(value) is not str or not value.strip() or len(value)>512:
        raise ResultError('INVALID_INPUT')
    return value


def _ats_ids(annotations, *, selected_api=False):
    found=[]
    for annotation in _array(annotations):
        _object(annotation, ('type','description')+(('location',) if selected_api else ()), ('type',))
        if selected_api and 'location' in annotation:
            location=_object(annotation['location'],('file','line','column'),('file','line','column'))
            if (type(location['file']) is not str or not location['file'].startswith('/work/package/')
                    or '..' in location['file'].split('/')
                    or any(type(location[k]) is not int or location[k]<1 for k in ('line','column'))):
                raise ResultError('INVALID_INPUT')
        if type(annotation['type']) is not str:
            raise ResultError('INVALID_INPUT')
        if annotation['type']=='ats.test_id':
            value=annotation.get('description')
            try:
                if type(value) is not str or str(UUID(value)) != value:
                    raise ValueError()
            except (ValueError, AttributeError):
                raise ResultError('INVALID_INPUT') from None
            found.append(value)
    return found


def read_playwright_report(document: dict, binding: ResultBindingV1, expected_paths: dict, *, selected_api=False):
    """Return loss-aware observations/issues/discrepancies with exact JSON pointers."""
    _object(document, ('config','suites','errors','stats'), ('config','suites','errors','stats'))
    config=_object(document['config'], (
        'version','projects','shard','forbidOnly','fullyParallel','globalSetup','globalTeardown',
        'globalTimeout','grep','grepInvert','maxFailures','metadata','preserveOutput','quiet',
        'reporter','reportSlowTests','rootDir','updateSnapshots','updateSourceMethod','workers','webServer') +
        (('configFile','runAgents','tags') if selected_api else ()),
        ('version','projects'))
    if config['version']!='1.58.2':
        raise ResultError('UNSUPPORTED_VERSION')
    if selected_api and (config.get('configFile')!='/work/package/playwright.config.ts' or config.get('tags') or config.get('runAgents')!='none'):
        raise ResultError('UNSUPPORTED_PROFILE')
    if config.get('shard') is not None or config.get('grep') not in (None,{}) or config.get('grepInvert') not in (None,{}):
        raise ResultError('UNSUPPORTED_PROFILE')
    projects={}
    for project in _array(config['projects']):
        _object(project, ('outputDir','repeatEach','retries','metadata','id','name','testDir','testIgnore','testMatch','timeout'),
                ('id','name','repeatEach','retries'))
        pid=_text(project['id']);name=_text(project['name'])
        if pid in projects:
            raise ResultError('AUTHORITY_MISMATCH')
        if type(project['repeatEach']) is not int or project['repeatEach']!=1 or type(project['retries']) is not int or not 0<=project['retries']<=9:
            raise ResultError('UNSUPPORTED_PROFILE')
        projects[pid]=name
    declared={c.runner_project_id:c for c in binding.configuration_bindings}
    if projects != {pid:c.runner_project_name for pid,c in declared.items()}:
        raise ResultError('AUTHORITY_MISMATCH')
    observations=[];issues=[];discrepancies=[];counts=Counter();nodes=defaultdict(list);native_ids=defaultdict(list)

    def ref(pointer):
        return EvidenceRefV1(schema_version=1,document_digest=binding.raw_report_digest,pointer=pointer)

    def discrepancy(code, tid, key, pointer):
        if len(discrepancies)>=MAX_DISCREPANCIES:
            raise ResultError('LIMIT_EXCEEDED')
        discrepancies.append(DiscrepancyV1(schema_version=1,code=code,test_id=tid,configuration_key=key,evidence=ref(pointer)))

    for i,_ in enumerate(_array(document['errors'])):
        if len(issues)>=MAX_ISSUES:
            raise ResultError('LIMIT_EXCEEDED')
        issues.append(RunnerIssueV1(schema_version=1,code='RUNNER_ERROR',phase='runner',test_id=None,configuration_key=None,evidence=ref('/errors/'+str(i))))

    def walk(suites, prefix):
        for si,suite in enumerate(_array(suites)):
            sp=prefix+'/'+str(si)
            _object(suite, ('title','file','line','column','specs','suites'), ('title','specs'))
            for ni,spec in enumerate(_array(suite['specs'])):
                np=sp+'/specs/'+str(ni)
                _object(spec, ('title','ok','tags','tests','id','file','line','column'), ('id','file','tests'))
                native_id=_text(spec['id']);path=spec['file']
                if type(path) is not str:
                    raise ResultError('INVALID_INPUT')
                for ti,test in enumerate(_array(spec['tests'])):
                    tp=np+'/tests/'+str(ti)
                    _object(test, ('timeout','annotations','expectedStatus','projectId','projectName','results','status'),
                            ('annotations','expectedStatus','projectId','projectName','results','status'))
                    pid=_text(test['projectId']);pn=_text(test['projectName']);conf=declared.get(pid)
                    key=conf.configuration_key if conf else None
                    if conf is None:
                        discrepancy('UNKNOWN_CONFIGURATION',None,None,tp)
                    elif pn!=conf.runner_project_name:
                        raise ResultError('AUTHORITY_MISMATCH')
                    ids=_ats_ids(test['annotations'],selected_api=selected_api);unique=set(ids)
                    tid=ids[0] if len(unique)==1 else None
                    if len(ids)>1:
                        for i,annotation in enumerate(test['annotations']):
                            if annotation['type']=='ats.test_id':
                                discrepancy('DUPLICATE_OBSERVATION' if len(unique)==1 else 'CONTRADICTORY_OBSERVATION',annotation['description'],key,tp+'/annotations/'+str(i))
                    if not ids:
                        discrepancy('MISSING_IDENTITY',None,key,tp)
                    expectations={'passed':'normal','failed':'expected_failure','skipped':'expected_skip'}
                    if type(test['expectedStatus']) is not str or test['expectedStatus'] not in expectations or type(test['status']) is not str or test['status'] not in ('expected','unexpected','skipped','flaky'):
                        raise ResultError('UNSUPPORTED_PROFILE')
                    counts[test['status']]+=1
                    if tid is not None and tid in expected_paths and path!=expected_paths[tid]:
                        discrepancy('SPEC_PATH_MISMATCH',tid,key,np)
                    nodes[(tid,key)].append((native_id,tp))
                    native_ids[(native_id,key)].append((tid,tp))
                    results=_array(test['results'])
                    if not results:
                        discrepancy('NO_ATTEMPT_RESULT',tid,key,tp)
                    for ri,result in enumerate(results):
                        rp=tp+'/results/'+str(ri)
                        _object(result, ('workerIndex','parallelIndex','status','duration','error','errors','stdout','stderr','retry','steps','startTime','annotations','attachments','errorLocation'),
                                ('status','retry','errors'))
                        statuses={'passed':'passed','failed':'failed','timedOut':'timed_out','skipped':'skipped','interrupted':'interrupted'}
                        if type(result['status']) is not str or result['status'] not in statuses:
                            raise ResultError('UNSUPPORTED_PROFILE')
                        if len(observations)>=MAX_OBSERVATIONS:
                            raise ResultError('LIMIT_EXCEEDED')
                        _array(result['errors'])
                        runtime_ids=_ats_ids(result.get('annotations',()),selected_api=selected_api)
                        if runtime_ids and (len(runtime_ids)!=1 or tid is None or runtime_ids[0]!=tid):
                            discrepancy('CONTRADICTORY_OBSERVATION',tid,key,rp)
                        if result['status']=='passed' and (result['errors'] or result.get('error')):
                            discrepancy('CONTRADICTORY_OBSERVATION',tid,key,rp)
                        observations.append(TestObservationV1(schema_version=1,test_id=tid,configuration_key=key,
                            retry_index=result['retry'],phase='test',outcome=statuses[result['status']],
                            expectation=expectations[test['expectedStatus']],native_status=result['status'],
                            runner_test_id=native_id,evidence=ref(rp)))
            walk(suite.get('suites',()),sp+'/suites')

    walk(document['suites'],'/suites')
    for (tid,key),occurrences in nodes.items():
        if tid is not None and len(occurrences)>1:
            for _,pointer in occurrences:
                discrepancy('DUPLICATE_OBSERVATION',tid,key,pointer)
    # JSON merges specs across projects; spec.id is scoped to configuration here.
    for (_,key),occurrences in native_ids.items():
        if len({tid for tid,_ in occurrences if tid is not None})>1:
            for tid,pointer in occurrences:
                discrepancy('RUNNER_ID_CONFLICT',tid,key,pointer)
    stats=_object(document['stats'], ('startTime','duration','expected','unexpected','skipped','flaky'), ('expected','unexpected','skipped','flaky'))
    for name in ('expected','unexpected','skipped','flaky'):
        if type(stats[name]) is not int or stats[name]<0:
            raise ResultError('INVALID_INPUT')
        if stats[name]!=counts[name]:
            discrepancy('SUMMARY_MISMATCH',None,None,'/stats/'+name)
    return observations,issues,discrepancies
