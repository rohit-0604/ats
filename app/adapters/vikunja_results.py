"""Vikunja host evidence, independently checked against native test claims."""


def host_issues(receipt,reconciled,counts):
    from app.core.selected_api_results import host_transcript_issues
    issues=host_transcript_issues(receipt,reconciled,counts,14);calls=receipt.get('calls',[])
    if (receipt.get('environment',{}).get('profile')!='owned-vikunja-api-worker-v2'
        or receipt.get('attempted_requests')!=len(calls) or receipt.get('uncertain_requests')):
        if 'HOST_TRANSCRIPT_INTEGRITY' not in issues:issues.insert(0,'HOST_TRANSCRIPT_INTEGRITY')
    if all(p.final_outcome=='passed' for p in reconciled.pairs):
        initial=receipt.get('initial_dataset') or {};final=receipt.get('final_dataset') or {}
        if (len(calls)!=14 or initial.get('integrity')!='ok' or final.get('integrity')!='ok'
            or initial.get('table_counts',{}).get('users')!=2 or initial.get('table_counts',{}).get('tasks')!=0
            or final.get('table_counts')!=initial.get('table_counts') or final.get('ids')!=initial.get('ids')
            or receipt.get('dataset_quality')!='quiescent_after_runner_report'):
            issues.append('FINAL_DATASET_CONFLICT')
    return issues
