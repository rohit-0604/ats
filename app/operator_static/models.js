export const labels = { passed: 'Passed', failed: 'Failed', skipped: 'Skipped', not_run: 'Not run', HOLD: 'Manual HOLD', deferred: 'Deferred', unverified: 'Unverified', unknown: 'Unknown', conflicting: 'Conflicting', finished: 'Completed', blocked: 'Blocked', approved: 'Approved', pending: 'Pending', rejected: 'Rejected', revoked: 'Revoked', timed_out: 'Timed out', error: 'Error', application_defect: 'Application defect', automation_defect: 'Automation defect', environment_failure: 'Environment failure', no_failure_observed: 'Control passed', diagnosed: 'Diagnosed', confirmed_scoped: 'Confirmed in this trial' };
export const caseNames = { control: 'Canonical ownership control', application: 'Ownership guard disabled', automation: 'Wrong resource binding', repair_sensitivity: 'Repaired probe · seeded build', environment: 'Target intentionally stopped' };
export function actualRun(data) { return data.runs.find(r => r.counts && r.baseline_digest === data.project.baseline_digest); }
export function orderedTests(run) { return [...run.tests].sort((a, b) => firstRequest(a) - firstRequest(b)); }
export function firstRequest(test) { return test.observations.length ? Math.min(...test.observations.map(o => o.ordinal)) : Infinity; }
export function allTests(data) { return data.runs.flatMap(run => run.tests.map(test => ({ test, run }))); }
export function allCases(data) { return data.batches.flatMap(batch => batch.cases.map(item => ({ item, batch }))); }
export function criterionName(data, id) { return data.criteria.find(c => c.criterion_id === id)?.title ?? id; }
export function validSnapshot(value) {
    if (!value || typeof value !== 'object')
        return false;
    const v = value;
    return v.schema_version === 1 && v.read_only === true && !!v.project && typeof v.project.project_id === 'string'
        && ['runs', 'batches', 'criteria', 'reviews', 'decisions', 'errors', 'blockers'].every(k => Array.isArray(v[k])) && !!v.coverage;
}
