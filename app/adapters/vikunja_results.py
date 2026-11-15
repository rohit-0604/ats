"""Vikunja host evidence, independently checked against native test claims."""


def host_issues(receipt,reconciled,counts):
    issues=[];calls=receipt.get('calls',[])
    if ([c.get('ordinal') for c in calls]!=list(range(1,len(calls)+1)) or len(calls)>14
        or receipt.get('environment',{}).get('profile')!='owned-vikunja-api-worker-v2'
        or receipt.get('attempted_requests')!=len(calls) or receipt.get('uncertain_requests')):
        issues.append('HOST_TRANSCRIPT_INTEGRITY')
    for pair in reconciled.pairs:
        if pair.final_outcome=='passed':
            observed=[c for c in calls if c.get('scenario_id')==pair.scenario_id]
            if len(observed)!=counts[pair.scenario_id] or not all(c.get('checks') and all(k.get('passed') is True for k in c['checks']) for c in observed):
                issues.append('RUNNER_PASS_WITHOUT_HOST_SUPPORT:'+pair.test_id)
    if all(p.final_outcome=='passed' for p in reconciled.pairs):
        initial=receipt.get('initial_dataset') or {};final=receipt.get('final_dataset') or {}
        if (len(calls)!=14 or initial.get('integrity')!='ok' or final.get('integrity')!='ok'
            or initial.get('table_counts',{}).get('users')!=2 or initial.get('table_counts',{}).get('tasks')!=0
            or final.get('table_counts')!=initial.get('table_counts') or final.get('ids')!=initial.get('ids')
            or receipt.get('dataset_quality')!='quiescent_after_runner_report'):
            issues.append('FINAL_DATASET_CONFLICT')
    return issues
