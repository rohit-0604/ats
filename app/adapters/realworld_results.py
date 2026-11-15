"""Preserved legacy RealWorld host-result checks."""


def host_issues(receipt,reconciled,counts):
    issues=[]
    calls=receipt.get('calls',[])
    if [c.get('ordinal') for c in calls]!=list(range(1,len(calls)+1)) or len(calls)>13:
        issues.append('HOST_TRANSCRIPT_INTEGRITY')
    for pair in reconciled.pairs:
        if pair.final_outcome=='passed':
            observed=[c for c in calls if c.get('scenario_id')==pair.scenario_id]
            if len(observed)!=counts[pair.scenario_id] or not all(c.get('checks') and all(check.get('passed') is True for check in c['checks']) for c in observed):
                issues.append('RUNNER_PASS_WITHOUT_HOST_SUPPORT:'+pair.test_id)
    if all(p.final_outcome=='passed' for p in reconciled.pairs):
        final=receipt.get('final_dataset') or {}
        if final.get('table_counts')!={'User':2,'Article':0,'Comment':0,'Tag':0}:
            issues.append('FINAL_DATASET_CONFLICT')
    return issues
