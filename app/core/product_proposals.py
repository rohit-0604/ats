"""Same-project proposal custody/replay. This is not a live-effect/billing ledger."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from app.baseline_contracts import UUIDText
from app.core.baseline_files import read_bounded, write_export
from app.core import package_review_service as reviews
from app.core.generation_proposal import (
    GroqProposalAdapter, LIVE_BLOCKERS, MAX_PROVIDER_RESPONSE, decode_provider_json,
    proposal_bytes, proposal_digest, unknown_usage,
)
from app.generation_contracts import (
    GenerationError, ProposalCancellationV1, ProposalOutcomeV1, ProposalProviderPolicyV1, ProposalRequestV1,
)


class ProductProposals:
    def __init__(self, workspace):
        self.workspace = workspace

    def _checkpoint(self, stage):
        """Trusted test fault seam, never selected by model or persisted input."""

    @staticmethod
    def _now():
        return datetime.now(timezone.utc)

    def _path(self, kind, request_id):
        # UUIDText is validated before interpolation, including direct API callers.
        from pydantic import TypeAdapter, ValidationError
        try:
            request_id = TypeAdapter(UUIDText).validate_python(request_id)
        except (ValueError, ValidationError):
            raise GenerationError('INVALID_PROPOSAL_INPUT') from None
        return self.workspace.path('ai-' + kind + '-' + request_id + '.json')

    def _publish(self, kind, record):
        path = self._path(kind, record.request_id)
        raw = proposal_bytes(record)
        if path.exists():
            if read_bounded(path) != raw:
                raise GenerationError('AI_REQUEST_ID_CONFLICT')
        else:
            write_export(path, raw)

    def request(self, request_id):
        result = ProposalRequestV1.model_validate(decode_provider_json(read_bounded(self._path('request', request_id))))
        b = self.workspace.binding
        if (result.request_id, result.workspace_id, result.project_id, result.thread_id, result.review_store_id) != (
                request_id, b.workspace_id, b.project.project_id, b.thread_id, b.review_store_id):
            raise GenerationError('AI_REQUEST_IDENTITY_MISMATCH')
        wire = self.workspace.get(result.wire_request_digest)
        if proposal_digest(wire) != result.wire_request_digest:
            raise GenerationError('AI_REQUEST_INTEGRITY_ERROR')
        return result

    def outcome(self, request):
        path = self._path('outcome', request.request_id)
        if not path.exists():
            return None
        result = ProposalOutcomeV1.model_validate(decode_provider_json(read_bounded(path)))
        if (result.request_id, result.request_digest) != (request.request_id, proposal_digest(proposal_bytes(request))):
            raise GenerationError('AI_REQUEST_IDENTITY_MISMATCH')
        return result

    def _parent(self, cursor, task):
        cursor = self.workspace.check_cursor(cursor)
        observation = self.workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest)
        review = observation.review
        if review.status != 'approved' or review.active_digest != cursor.baseline_digest:
            raise GenerationError('BASELINE_NOT_ACTIVE')
        plan = self.workspace.plan(cursor) if task == 'automation' else None
        token = None
        if task == 'automation':
            if plan is None:
                raise GenerationError('PLAN_REQUIRED')
            from app.selected_plan_contracts import SelectedPlanDraftV1
            if isinstance(plan,SelectedPlanDraftV1):
                raise GenerationError('SELECTED_DESIGN_M2_UNQUALIFIED')
            assessment = reviews.assess_plan_review(self.workspace.reviews, self.workspace.baseline, plan.digest)
            if not assessment.plan_review_effective:
                raise GenerationError('PLAN_NOT_REVIEWED')
            token = assessment.plan_approval_sequence
            review = assessment.baseline_review
        return observation.snapshot, plan, review.decision_sequence, token

    def prepare(self, cursor, task, policy_raw, request_id, response_raw=None):
        policy = ProposalProviderPolicyV1.model_validate(decode_provider_json(policy_raw, 16384))
        baseline, plan, base_token, plan_token = self._parent(cursor, task)
        adapter = GroqProposalAdapter(policy)
        wire = adapter.prepare(task, baseline, plan)
        response_digest = None
        if response_raw is not None:
            if type(response_raw) is not bytes or len(response_raw) > MAX_PROVIDER_RESPONSE:
                raise GenerationError('PROVIDER_OUTPUT_LIMIT')
            response_digest = proposal_digest(response_raw)
        mode = 'dry_run' if response_raw is not None else 'live_disabled'
        path = self._path('request', request_id)
        if path.exists():
            old = self.request(request_id)
            if (old.task, old.policy, old.mode, old.response_digest, old.wire_request_digest) != (
                    task, policy, mode, response_digest, proposal_digest(wire)):
                raise GenerationError('AI_REQUEST_ID_CONFLICT')
            return old
        if len(list(self.workspace.root.glob('ai-request-*.json'))) >= 64:
            raise GenerationError('PROPOSAL_JOURNAL_LIMIT')
        now = self._now()
        stamp = lambda dt: dt.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        request = ProposalRequestV1(schema_version=1, request_id=request_id,
            workspace_id=cursor.workspace_id, project_id=cursor.project_id, thread_id=cursor.thread_id,
            review_store_id=cursor.review_store_id, task=task, mode=mode,
            baseline_digest=baseline.digest, baseline_approval_sequence=base_token,
            plan_digest=plan.digest if plan else None, plan_approval_sequence=plan_token,
            prior_plan_input_digest=cursor.plan_input_digest,
            prior_package_input_digest=getattr(cursor, 'package_input_digest', None), policy=policy,
            wire_request_digest=proposal_digest(wire), response_digest=response_digest,
            created_at=stamp(now), expires_at=stamp(now + timedelta(seconds=policy.deadline_seconds)))
        self.workspace._put_bytes(wire)
        if response_raw is not None:
            self.workspace._put_bytes(response_raw)
        self._publish('request', request)
        self._checkpoint('request_persisted')
        return request

    def apply(self, cursor, request_id):
        request = self.request(request_id)
        baseline, plan, base_token, plan_token = self._parent(cursor, request.task)
        if (baseline.digest, plan.digest if plan else None, base_token, plan_token) != (
                request.baseline_digest, request.plan_digest, request.baseline_approval_sequence, request.plan_approval_sequence):
            raise GenerationError('AI_PARENT_REVIEW_CHANGED')
        result = self.outcome(request)
        cancel_path = self._path('cancel', request_id)
        if cancel_path.exists():
            cancelled = ProposalCancellationV1.model_validate(decode_provider_json(read_bounded(cancel_path)))
            if cancelled.request_id != request_id or cancelled.request_digest != proposal_digest(proposal_bytes(request)):
                raise GenerationError('AI_REQUEST_IDENTITY_MISMATCH')
            return cursor
        if result is None:
            usage = unknown_usage(request.policy)
            candidate = None; provider_id = None
            try:
                if request.mode != 'dry_run':
                    code, status = LIVE_BLOCKERS[0], 'blocked'
                    usage = unknown_usage(request.policy, 'no_dispatch')
                elif self._now().strftime('%Y-%m-%dT%H:%M:%S.%fZ') > request.expires_at:
                    code, status = 'PROPOSAL_DEADLINE_EXPIRED', 'unknown'
                else:
                    adapter = GroqProposalAdapter(request.policy)
                    value, usage, provider_id = adapter.response(self.workspace.get(request.response_digest))
                    raw = adapter.candidate(request.task, value, baseline, plan)
                    if self._now().strftime('%Y-%m-%dT%H:%M:%S.%fZ') > request.expires_at:
                        raise GenerationError('PROPOSAL_DEADLINE_EXPIRED')
                    candidate = self.workspace._put_bytes(raw)
                    code, status = 'PROPOSAL_REQUIRES_HUMAN_REVIEW', 'candidate'
            except GenerationError as error:
                usage = getattr(error, 'usage', usage)
                code = error.code
                status = 'unknown' if code.endswith('_UNKNOWN') else 'failed'
            result = ProposalOutcomeV1(schema_version=1, request_id=request_id,
                request_digest=proposal_digest(proposal_bytes(request)), status=status, code=code,
                candidate_digest=candidate, provider_request_id=provider_id, usage=usage,
                provenance='offline_simulation')
            self._publish('outcome', result)
            self._checkpoint('outcome_persisted')
        if result.status != 'candidate':
            return cursor
        # Re-observe effective parent authority after processing; neither request nor
        # checkpoint is an approval. This is not atomic live dispatch admission.
        _, _, current_base, current_plan = self._parent(cursor, request.task)
        if (current_base, current_plan) != (base_token, plan_token):
            raise GenerationError('AI_PARENT_REVIEW_CHANGED')
        selected = cursor.plan_input_digest if request.task == 'scenarios' else getattr(cursor, 'package_input_digest', None)
        prior = request.prior_plan_input_digest if request.task == 'scenarios' else request.prior_package_input_digest
        if selected not in (prior, result.candidate_digest):
            raise GenerationError('AI_SELECTION_CHANGED')
        raw = self.workspace.get(result.candidate_digest)
        updated = (self.workspace.submit_plan(cursor, raw) if request.task == 'scenarios'
                   else self.workspace.submit_package(cursor, raw))
        self._checkpoint('candidate_registered')
        return updated

    def cancel(self, request_id):
        request = self.request(request_id)
        self._publish('cancel', ProposalCancellationV1(schema_version=1, request_id=request_id,
            request_digest=proposal_digest(proposal_bytes(request))))

    def inspect(self, request_id, *, include_candidate=False):
        request = self.request(request_id)
        outcome = self.outcome(request)
        result = dict(request=request.model_dump(mode='json'), outcome=outcome.model_dump(mode='json') if outcome else None,
            cancelled=self._path('cancel', request_id).exists(), live_dispatch='disabled',
            live_blockers=list(LIVE_BLOCKERS), semantic_quality='unverified_human_review_required',
            billed_cost='unknown_not_a_live_ledger', retry='disabled', execution='disabled')
        if include_candidate:
            result['prepared_request'] = decode_provider_json(self.workspace.get(request.wire_request_digest))
            if outcome and outcome.candidate_digest:
                # M2's own decoder accepts its explicitly bounded base64 payloads.
                from app.artifact_contracts import bounded_artifact_json
                result['candidate'] = bounded_artifact_json(self.workspace.get(outcome.candidate_digest))
        return result
