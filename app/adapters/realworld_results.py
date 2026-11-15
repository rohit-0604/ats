"""Preserved legacy RealWorld host-result checks."""


def host_issues(receipt,reconciled,counts):
    from app.core.selected_api_results import host_transcript_issues
    issues=host_transcript_issues(receipt,reconciled,counts,13)
    if all(p.final_outcome=='passed' for p in reconciled.pairs):
        final=receipt.get('final_dataset') or {}
        if final.get('table_counts')!={'User':2,'Article':0,'Comment':0,'Tag':0}:
            issues.append('FINAL_DATASET_CONFLICT')
    return issues
