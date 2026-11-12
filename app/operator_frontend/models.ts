/** Presentation-only types. Existing Python contracts retain authority. */
export type Scalar = string | number | boolean | null;
export interface Check {
    name: string;
    operator: string;
    expected: Scalar;
    observed: Scalar;
    passed: boolean;
}
export interface Source {
    evidence_id: string;
    reference: string;
    excerpt: string;
    content_digest: string;
}
export interface Scenario {
    scenario_id: string;
    criterion_id: string;
    plan_digest: string;
    title: string;
    preconditions: string[];
    steps: string[];
}
export interface Criterion {
    criterion_id: string;
    requirement_id: string;
    title: string;
    action: string;
    expected_outcome: string;
    status: string;
    origin: string;
    support: string;
    rationale: string;
    test_ids: string[];
    sources: Source[];
    scenarios: Scenario[];
}
export interface ApprovedStep {
    method: string;
    route: string;
    status: number;
    actor: string;
    resource_binding?: string | null;
    session_binding?: string | null;
    checks: {
        path: string;
        operator: string;
        value: Scalar;
    }[];
}
export interface Call {
    ordinal: number;
    method: string;
    status: number;
    transport_ms: number;
    actor: string;
    path?: string;
    session_bound?: boolean;
    response_bytes?: number;
    checks: Check[];
}
export interface Test {
    test_id: string;
    scenario_id: string;
    criterion_id: string;
    requirement_id: string;
    outcome: string;
    title: string;
    expected_outcome: string;
    dependencies?: {
        scenario_id: string;
        title: string;
        criterion_id: string;
    }[];
    approved_steps: ApprovedStep[];
    assertion_sources: {
        path: string;
        start_byte: number;
        end_byte: number;
        content: string;
    }[];
    observations: Call[];
}
export interface Run {
    started_at: string;
    run_id: string;
    packet_digest: string;
    execution: string;
    failure: string | null;
    image_digest: string;
    package_digest: string;
    environment: string;
    application_requests: number | null;
    elapsed_ms: number | null;
    tests: Test[];
    counts: Record<string, number> | null;
    evidence_state: string;
    manual_hold: number | null;
    deferred: number | null;
    baseline_digest?: string;
    plan_digest?: string;
    original_m3?: string;
    report_digest?: string;
}
export interface Observation {
    observation_id: string;
    run_id: string;
    criterion_id: string;
    test_id: string;
    oracle_digest: string;
    oracle_text: string;
    build_digest: string;
    environment_digest: string;
    artifact_digest: string;
    operation: string;
    original_failure: string;
    transport_error: string | null;
    source: string;
    custody: string;
    actor_verified: boolean;
    target_ready: boolean;
    checks: Check[];
    evidence: {
        kind: string;
        digest: string;
        pointer: string;
    }[];
}
export interface Finding {
    category: string;
    state: string;
    reason: string;
    evidence_scope: string;
}
export interface DiagnosticCase {
    case: string;
    run_id: string;
    native_failed: boolean;
    application_requests: number;
    diagnosis_digest: string;
    outcome: string;
    image_digest: string;
    package_digest: string;
    target_variant: string;
    findings: Finding[];
    observation: Observation;
    controls: Observation[];
    alternatives: string[];
    uncertainty: string[];
}
export interface Repair {
    status: string;
    mechanism: string;
    diff: string;
    oracle_digest: string;
    test_id: string;
    criterion_id: string;
    broken_package_digest: string;
    proposed_package_digest: string;
    review_scope: string;
    oracle_preserved: boolean;
    automatically_applied: boolean;
    experimental_review_packet: string;
    original_package_promoted: boolean;
    correct_build: Observation;
    defective_build: Observation;
}
export interface Batch {
    started_at: string;
    batch_id: string;
    execution: string;
    report_digest: string;
    packet_digest: string;
    elapsed_ms: number;
    application_requests: number;
    qualification_scope: string;
    evidence_scope: string;
    production_trust_qualified: boolean;
    inner_m3: string;
    cases: DiagnosticCase[];
    repair: Repair | null;
}
export interface Review {
    kind: string;
    subject: string;
    status: string;
    effective: boolean;
    sequence: number | null;
    blockers: string[];
    baseline_digest?: string;
}
export interface Decision {
    kind: string;
    subject: string;
    decision: string;
    sequence: number;
    recorded_at: string;
    note: string;
    reviewer: string;
}
export interface Snapshot {
    schema_version: 1;
    read_only: true;
    project: {
        project_id: string;
        title: string;
        baseline_digest: string;
        requirements: number;
        criteria: number;
    };
    runs: Run[];
    batches: Batch[];
    criteria: Criterion[];
    reviews: Review[];
    decisions: Decision[];
    coverage: Record<string, number>;
    blockers: string[];
    errors: {
        kind: string;
        identity: string;
        code: string;
        message: string;
    }[];
    assurance: Record<string, Scalar>;
}
export interface ViewContext {
    data: Snapshot;
    selected?: string;
    nested?: string;
    filters: Map<string, string>;
    navigate: (route: string) => void;
}
export const labels: Record<string, string> = { passed: 'Passed', failed: 'Failed', skipped: 'Skipped', not_run: 'Not run', HOLD: 'Manual HOLD', deferred: 'Deferred', unverified: 'Unverified', unknown: 'Unknown', conflicting: 'Conflicting', finished: 'Completed', blocked: 'Blocked', approved: 'Approved', pending: 'Pending', rejected: 'Rejected', revoked: 'Revoked', timed_out: 'Timed out', error: 'Error', application_defect: 'Application defect', automation_defect: 'Automation defect', environment_failure: 'Environment failure', no_failure_observed: 'Control passed', diagnosed: 'Diagnosed', confirmed_scoped: 'Confirmed in this trial' };
export const caseNames: Record<string, string> = { control: 'Canonical ownership control', application: 'Ownership guard disabled', automation: 'Wrong resource binding', repair_sensitivity: 'Repaired probe · seeded build', environment: 'Target intentionally stopped' };
export function actualRun(data: Snapshot): Run | undefined { return data.runs.find(r => r.counts && r.baseline_digest === data.project.baseline_digest); }
export function orderedTests(run: Run): Test[] { return [...run.tests].sort((a, b) => firstRequest(a) - firstRequest(b)); }
export function firstRequest(test: Test): number { return test.observations.length ? Math.min(...test.observations.map(o => o.ordinal)) : Infinity; }
export function allTests(data: Snapshot): {
    test: Test;
    run: Run;
}[] { return data.runs.flatMap(run => run.tests.map(test => ({ test, run }))); }
export function allCases(data: Snapshot): {
    item: DiagnosticCase;
    batch: Batch;
}[] { return data.batches.flatMap(batch => batch.cases.map(item => ({ item, batch }))); }
export function criterionName(data: Snapshot, id: string): string { return data.criteria.find(c => c.criterion_id === id)?.title ?? id; }
export function validSnapshot(value: unknown): value is Snapshot {
    if (!value || typeof value !== 'object')
        return false;
    const v = value as Partial<Snapshot>;
    return v.schema_version === 1 && v.read_only === true && !!v.project && typeof v.project.project_id === 'string'
        && ['runs', 'batches', 'criteria', 'reviews', 'decisions', 'errors', 'blockers'].every(k => Array.isArray((v as Record<string, unknown>)[k])) && !!v.coverage;
}
