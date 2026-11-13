"""Explicit local product files and public M0/M1/M2-R adapters, no legacy imports."""
from __future__ import annotations

from contextlib import closing, contextmanager
import hashlib
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from app.baseline_contracts import (
    BaselineSnapshotV1, ReviewCommandV1 as BaselineCommand,
    canonical_bytes, parse_json, validate_model,
)
from app.product_contracts import (
    ProductBindingV1, ProductCursorV1, ProductCursorV2, ProductError,
    ProductReviewRequestV1, ProductReviewRequestV2, parse_cursor,
    parse_product_request, upgrade_cursor,
)
from app.core.baseline_files import read_bounded, validate_path, write_export
from app.core.baseline_review import approval_blockers, freeze_baseline, validate_draft
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.core import package_review_service as reviews
from app.core.artifact_service import prepare_artifact
from app.core.generation_proposal import GenerationInputV1, InertFileProposalAdapter
from app.artifact_contracts import ArtifactPackageV1, canonical_artifact_bytes
from app.selected_artifact_contracts import (
    SelectedApiPackageV1, is_selected, canonical_package_bytes,
)
from app.plan_contracts import canonical_plan_bytes
from app.plan_contracts import ScenarioPlanV1
from app.core.selected_plan_policy import prepare_plan
from app.selected_plan_contracts import parse_plan_draft, SelectedPlanDraftV1
from app.review_contracts import ReviewCommandV1 as PlanCommand


def byte_digest(raw: bytes) -> str:
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def file_identity(path: Path) -> str:
    info = path.stat()
    if info.st_nlink != 1:
        raise ProductError('PATH_POLICY')
    return f'{info.st_dev}:{info.st_ino}'


class ProductWorkspace:
    """One trusted local operator/project. All mutable orchestration is serialized.

    Existing stores retain their own CAS and transactions. The advisory product lock
    protects checkpoint updates, not independently invoked M0/M2-R operations.
    """
    def __init__(self, root: str | Path):
        self.root = Path(root).absolute()
        self.binding = validate_model(ProductBindingV1, parse_json(read_bounded(self.path('project.json'))))
        self.baseline = ReviewStore(self.path('baseline.sqlite3'))
        self.reviews = PackageReviewStore(self.path('reviews.sqlite3'))
        self._package_cache: tuple[str, str, ArtifactPackageV1] | None = None
        self.verify()

    def path(self, name: str) -> Path:
        path = validate_path(self.root / name)
        if path.parent != self.root.resolve():
            raise ProductError('PATH_POLICY')
        return path

    @classmethod
    def initialize(cls, root: str | Path, reviewer: str, project_id: str | None = None) -> ProductWorkspace:
        root = Path(root).absolute()
        # validate_path intentionally accepts files, so validate a child to check
        # all existing directory components before the one explicit mkdir.
        validate_path(root.parent / (root.name + '.probe'))
        if root.exists():
            raise ProductError('WORKSPACE_EXISTS')
        root.mkdir(mode=0o700)
        baseline = root / 'baseline.sqlite3'
        ReviewStore.initialize(baseline)
        project = ReviewStore(baseline).create_project(project_id or str(uuid4()), reviewer)
        metadata = PackageReviewStore.initialize(root / 'reviews.sqlite3', project)
        # Create only the separate checkpoint DB; never issue SQL against app stores.
        with closing(sqlite3.connect(root / 'checkpoints.sqlite3')) as con:
            con.execute('PRAGMA user_version=1')
        write_export(root / 'operator.lock', b'0')
        binding = ProductBindingV1(schema_version=1, workspace_id=str(uuid4()), thread_id=str(uuid4()),
            project=project, review_store_id=metadata.store_id, root=str(root.resolve()),
            baseline_file=file_identity(baseline), review_file=file_identity(root / 'reviews.sqlite3'),
            checkpoint_file=file_identity(root / 'checkpoints.sqlite3'))
        write_export(root / 'project.json', canonical_bytes(binding))
        return cls(root)

    def verify(self) -> None:
        b = self.binding
        if str(self.root.resolve()) != b.root:
            raise ProductError('WORKSPACE_IDENTITY_MISMATCH')
        for name, expected in (('baseline.sqlite3', b.baseline_file), ('reviews.sqlite3', b.review_file),
                               ('checkpoints.sqlite3', b.checkpoint_file)):
            if file_identity(self.path(name)) != expected:
                raise ProductError('STORE_IDENTITY_MISMATCH')
        view = self.reviews.snapshot()
        if view.metadata.store_id != b.review_store_id or view.metadata.project != b.project:
            raise ProductError('STORE_IDENTITY_MISMATCH')
        # Public read-only API validates M0 before its first snapshot exists.
        self.baseline.history(b.project.project_id, limit=1)

    @contextmanager
    def locked(self):
        with self.path('operator.lock').open('r+b') as lock:
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise ProductError('WORKSPACE_BUSY') from None
            try:
                self.verify()
                self._package_cache = None
                yield
            finally:
                self._package_cache = None
                lock.seek(0)
                if os.name == 'nt':
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(lock, fcntl.LOCK_UN)

    def put(self, raw: bytes) -> str:
        parse_json(raw)
        return self._put_bytes(raw)

    def _put_bytes(self, raw: bytes) -> str:
        # Callers validate their own bounded wire schema first. M2's payload strings
        # intentionally exceed M0 ordinary-string limits; never decode them as M0.
        digest = byte_digest(raw)
        path = self.path(digest[7:] + '.json')
        if path.exists():
            if read_bounded(path) != raw:
                raise ProductError('INPUT_INTEGRITY_ERROR')
        else:
            write_export(path, raw)
        return digest

    def get(self, digest: str) -> bytes:
        # Digest fields are validated by their enclosing contract first.
        path = self.path(digest.removeprefix('sha256:') + '.json')
        raw = read_bounded(path)
        if byte_digest(raw) != digest:
            raise ProductError('INPUT_INTEGRITY_ERROR')
        return raw

    def cursor(self, source: str, baseline: str) -> ProductCursorV1:
        b = self.binding
        return ProductCursorV1(schema_version=1, workspace_id=b.workspace_id, project_id=b.project.project_id,
            thread_id=b.thread_id, review_store_id=b.review_store_id, source_digest=source,
            baseline_digest=baseline, plan_input_digest=None, pending_request_id=None)

    def check_cursor(self, value: dict | ProductCursorV1) -> ProductCursorV1:
        c = parse_cursor(value)
        b = self.binding
        if (c.workspace_id, c.project_id, c.thread_id, c.review_store_id) != (
                b.workspace_id, b.project.project_id, b.thread_id, b.review_store_id):
            raise ProductError('CURSOR_IDENTITY_MISMATCH')
        raw = self.get(c.source_digest)
        snapshot = self.snapshot(c.baseline_digest)
        if snapshot.project_id != c.project_id:
            raise ProductError('PROJECT_MISMATCH')
        self.check_source(snapshot, raw)
        if c.plan_input_digest:
            draft = parse_plan_draft(self.get(c.plan_input_digest))
            if (draft.project_id, draft.baseline_digest) != (c.project_id, c.baseline_digest):
                raise ProductError('SUBJECT_MISMATCH')
        if isinstance(c, ProductCursorV2) and c.package_input_digest:
            package = self.package(c)
            if package is None or (package.manifest.project_id, package.manifest.baseline_digest) != (c.project_id, c.baseline_digest):
                raise ProductError('SUBJECT_MISMATCH')
        return c

    @staticmethod
    def check_source(snapshot: BaselineSnapshotV1, source: bytes) -> None:
        documents = [s for s in snapshot.sources if s.kind == 'document']
        value=parse_json(source)
        if isinstance(value,dict) and value.get('format')=='ats_public_evidence_bundle_v1':
            from app.evidence_bundle_contracts import PublicEvidenceBundle
            bundle=PublicEvidenceBundle.model_validate(value)
            if (not documents or set(bundle.materials)!={s.content_digest for s in documents}
                    or any(byte_digest(text.encode())!=digest for digest,text in bundle.materials.items())):
                raise ProductError('SOURCE_DIGEST_MISMATCH')
            return
        if not documents or any(s.content_digest != byte_digest(source) for s in documents):
            raise ProductError('SOURCE_DIGEST_MISMATCH')

    def import_cursor(self, source: bytes, draft_raw: bytes, previous: ProductCursorV1 | None) -> ProductCursorV1:
        parse_json(source)
        snapshot = freeze_baseline(validate_draft(draft_raw))
        if snapshot.project_id != self.binding.project.project_id:
            raise ProductError('PROJECT_MISMATCH')
        self.check_source(snapshot, source)
        if previous:
            previous = self.check_cursor(previous)
            if snapshot.digest == previous.baseline_digest:
                return previous
            selected = self.baseline.inspect(previous.project_id, previous.baseline_digest)
            # M0 approval lineage follows the last approved head. Pending/rejected
            # candidates are immutable alternatives, not new approved parents.
            if snapshot.parent_digest != selected.review.head_digest:
                raise ProductError('BASELINE_REVISION_REQUIRED')
            if selected.review.head_digest != previous.baseline_digest:
                # Candidate-selection continuity is stricter than M0's approved-head
                # lineage: correcting a rejected proposal must retain its scope too.
                old, new = selected.snapshot, snapshot
                reqs = {r.requirement_id: r for r in new.requirements}
                criteria = {c.criterion_id: c for c in new.criteria}
                sources = {s.evidence_id: s for s in new.sources}
                if (any(r.requirement_id not in reqs or reqs[r.requirement_id].legacy != r.legacy for r in old.requirements)
                        or any(c.criterion_id not in criteria or criteria[c.criterion_id].requirement_id != c.requirement_id for c in old.criteria)
                        or any(sources.get(s.evidence_id) != s for s in old.sources)):
                    raise ProductError('PARENT_ID_LOSS')
        elif snapshot.parent_digest is not None:
            raise ProductError('BASELINE_REVISION_REQUIRED')
        source_digest = self.put(source)
        # M0's digest covers the body (without digest), not full snapshot bytes.
        self._snapshot_reference(snapshot)
        # Validate/store before changing the selected checkpoint. An invalid child
        # must leave the usable previous selection intact. Graph replay repeats this
        # same exact idempotent insertion; there is no approval here.
        self.baseline.store_snapshot(snapshot)
        result = self.cursor(source_digest, snapshot.digest)
        return upgrade_cursor(result) if isinstance(previous, ProductCursorV2) else result

    def _snapshot_reference(self, snapshot: BaselineSnapshotV1) -> None:
        path = self.path('baseline-' + snapshot.digest[7:] + '.json')
        raw = canonical_bytes(snapshot)
        if path.exists():
            if read_bounded(path) != raw:
                raise ProductError('INPUT_INTEGRITY_ERROR')
        else:
            write_export(path, raw)

    def snapshot(self, digest: str) -> BaselineSnapshotV1:
        raw = read_bounded(self.path('baseline-' + digest[7:] + '.json'))
        snapshot = validate_model(BaselineSnapshotV1, parse_json(raw))
        if snapshot.digest != digest:
            raise ProductError('INPUT_INTEGRITY_ERROR')
        return snapshot

    def plan(self, cursor: ProductCursorV1) -> ScenarioPlanV1 | None:
        if cursor.plan_input_digest is None:
            return None
        return prepare_plan(self.baseline, parse_plan_draft(self.get(cursor.plan_input_digest)))[0]

    def scenario_coverage(self, cursor: ProductCursorV1, plan: ScenarioPlanV1 | None=None) -> dict | None:
        from app.core.scenario_coverage import CoverageBindingV1, CoverageMappingV1, assess_coverage
        binding_path=self.path('coverage-inventory-'+cursor.baseline_digest[7:]+'.json')
        if not binding_path.exists():return None
        binding=CoverageBindingV1.model_validate(parse_json(read_bounded(binding_path)))
        if (binding.project_id,binding.baseline_digest)!=(cursor.project_id,cursor.baseline_digest):
            raise ProductError('COVERAGE_BASELINE_MISMATCH')
        plan=plan or self.plan(cursor)
        if plan is None:return None
        map_path=self.path('coverage-map-'+plan.digest[7:]+'.json')
        mapping=CoverageMappingV1.model_validate(parse_json(read_bounded(map_path))) if map_path.exists() else None
        return assess_coverage(plan,parse_json(self.get(binding.inventory_digest)),self.snapshot(cursor.baseline_digest),mapping)

    def register_scenario_coverage(self, cursor: ProductCursorV1, inventory: object, mapping: object | None=None) -> None:
        from app.core.scenario_coverage import CoverageBindingV1, CoverageMappingV1, validate_inventory, assess_coverage
        from app.core.generation_proposal import proposal_bytes, proposal_digest
        cursor=self.check_cursor(cursor)
        observation=self.baseline.inspect(cursor.project_id,cursor.baseline_digest)
        if observation.review.status!='approved' or observation.review.active_digest!=cursor.baseline_digest:
            raise ProductError('BASELINE_NOT_ACTIVE')
        inventory=validate_inventory(inventory,observation.snapshot)
        binding=CoverageBindingV1(schema_version=1,project_id=cursor.project_id,
            baseline_digest=cursor.baseline_digest,inventory_digest=proposal_digest(proposal_bytes(inventory)))
        path=self.path('coverage-inventory-'+cursor.baseline_digest[7:]+'.json')
        if path.exists() and read_bounded(path)!=proposal_bytes(binding):
            raise ProductError('COVERAGE_INVENTORY_CONFLICT')
        plan=self.plan(cursor)
        if not path.exists() and plan and reviews.assess_plan_review(self.reviews,self.baseline,plan.digest).plan_review_effective:
            raise ProductError('PLAN_ALREADY_REVIEWED')
        map_path=None
        if mapping is not None:
            if plan is None:raise ProductError('SCENARIO_PROPOSAL_REQUIRED')
            mapping=CoverageMappingV1.model_validate(mapping)
            assess_coverage(plan,inventory,observation.snapshot,mapping)
            map_path=self.path('coverage-map-'+plan.digest[7:]+'.json')
            if map_path.exists() and read_bounded(map_path)!=proposal_bytes(mapping):
                raise ProductError('COVERAGE_MAPPING_CONFLICT')
        self.put(proposal_bytes(inventory))
        if not path.exists():write_export(path,proposal_bytes(binding))
        if map_path is not None and not map_path.exists():write_export(map_path,proposal_bytes(mapping))

    def require_scenario_coverage(self, cursor: ProductCursorV1) -> None:
        coverage=self.scenario_coverage(cursor)
        if coverage is not None and not coverage['approval_eligible']:
            raise ProductError('SCENARIO_COVERAGE_INCOMPLETE')

    def submit_plan(self, cursor: ProductCursorV1, raw: bytes) -> ProductCursorV1:
        cursor = self.check_cursor(cursor)
        draft = parse_plan_draft(raw)
        if (draft.project_id, draft.baseline_digest) != (cursor.project_id, cursor.baseline_digest):
            raise ProductError('SUBJECT_MISMATCH')
        # Validate all references/dispositions through the actual public service.
        plan, _ = prepare_plan(self.baseline, draft)
        reviews.register_plan(self.reviews, self.baseline, canonical_plan_bytes(plan))
        changes = {'plan_input_digest': self.put(raw), 'pending_request_id': None}
        if isinstance(cursor, ProductCursorV2):
            previous = self.plan(cursor)
            if previous is None or previous.digest != plan.digest:
                changes['package_input_digest'] = None
        return cursor.model_copy(update=changes)

    def package(self, cursor: ProductCursorV1) -> ArtifactPackageV1 | None:
        if not isinstance(cursor, ProductCursorV2) or cursor.package_input_digest is None:
            return None
        plan = self.plan(cursor)
        if plan is None:
            raise ProductError('SCENARIO_PROPOSAL_REQUIRED')
        raw = self.get(cursor.package_input_digest)  # Recheck immutable byte identity on every read.
        key = cursor.package_input_digest, plan.digest
        if self._package_cache is None or self._package_cache[:2] != key:
            if isinstance(plan,SelectedPlanDraftV1) and is_selected(raw):
                from app.core.selected_artifact_policy import freeze_selected
                package = freeze_selected(raw, plan, self.snapshot(cursor.baseline_digest))
            else:
                package = prepare_artifact(self.baseline, raw, plan)[0]
            self._package_cache = (*key, package)
        # Only immutable content is memoized within the operator lock. Effective
        # reviews/assessment tokens are always freshly observed by M2-R.
        return self._package_cache[2]

    def submit_package(self, cursor: ProductCursorV1, raw: bytes) -> ProductCursorV2:
        if isinstance(self.plan(cursor),SelectedPlanDraftV1):
            if not is_selected(raw):
                raise ProductError('SELECTED_DESIGN_M2_UNQUALIFIED')
            return self._submit_selected_package(cursor, raw)
        cursor = self.check_cursor(cursor)
        self.require_scenario_coverage(cursor)
        plan = self.plan(cursor)
        if plan is None:
            raise ProductError('SCENARIO_PROPOSAL_REQUIRED')
        if not reviews.assess_plan_review(self.reviews, self.baseline, plan.digest).plan_review_effective:
            raise ProductError('PLAN_NOT_REVIEWED')
        inputs = GenerationInputV1(schema_version=1, baseline=self.snapshot(cursor.baseline_digest), plan=plan)
        candidate = InertFileProposalAdapter(raw).propose(inputs)
        package, assessment = prepare_artifact(self.baseline, canonical_artifact_bytes(candidate), plan)
        if assessment.disposition != 'ready_for_review_design':
            raise ProductError('PACKAGE_INCOMPLETE')
        # Registration grants no approval. Invalid/incomplete candidates never replace
        # the selected checkpoint; successful replay retains the exact package bytes.
        reviews.register_package(self.reviews, self.baseline, canonical_artifact_bytes(package))
        reference = self._put_bytes(raw)
        self._package_cache = (reference, plan.digest, package)
        return upgrade_cursor(cursor).model_copy(update={
            'package_input_digest': reference, 'pending_request_id': None})

    def _submit_selected_package(self, cursor, raw):
        from app.core.selected_artifact_policy import prepare_selected
        cursor = self.check_cursor(cursor)
        plan = self.plan(cursor)
        package, assessment = prepare_selected(self.baseline, self.reviews, raw, plan)
        if assessment.disposition != 'ready_for_review_design':
            raise ProductError('PACKAGE_INCOMPLETE')
        reviews.register_package(self.reviews, self.baseline, canonical_package_bytes(package))
        reference = self._put_bytes(raw)
        self._package_cache = (reference, plan.digest, package)
        return upgrade_cursor(cursor).model_copy(update={
            'package_input_digest': reference, 'pending_request_id': None})

    def selected_subject(self, cursor: ProductCursorV1, kind: str) -> str | None:
        if kind == 'baseline':
            return cursor.baseline_digest
        subject = self.plan(cursor) if kind == 'plan' else self.package(cursor)
        return subject.digest if subject else None

    def request(self, cursor: ProductCursorV1, kind: str, command: dict) -> ProductCursorV1:
        if kind not in ('baseline', 'plan', 'package'):
            raise ProductError('INVALID_INPUT')
        cursor = self.check_cursor(cursor)
        cls = BaselineCommand if kind == 'baseline' else PlanCommand
        cmd = validate_model(cls, command) if kind == 'baseline' else cls.model_validate(command)
        selected = self.selected_subject(cursor, kind)
        if cmd.project_id != cursor.project_id or cmd.subject_digest != selected or kind != 'baseline' and cmd.kind != kind:
            raise ProductError('SUBJECT_MISMATCH')
        if kind=='plan' and cmd.decision=='approve':self.require_scenario_coverage(cursor)
        cls = ProductReviewRequestV2 if kind == 'package' else ProductReviewRequestV1
        ref = cls(schema_version=2 if kind == 'package' else 1, workspace_id=cursor.workspace_id,
            project_id=cursor.project_id, thread_id=cursor.thread_id, review_store_id=cursor.review_store_id,
            kind=kind, command_digest=self.put(canonical_bytes(cmd)))
        path = self.path('request-' + cmd.request_id + '.json')
        raw = canonical_bytes(ref)
        if path.exists():
            if read_bounded(path) != raw:
                raise ProductError('REQUEST_ID_CONFLICT')
        else:
            write_export(path, raw)
        return cursor.model_copy(update={'pending_request_id': cmd.request_id})

    def apply_request(self, cursor: ProductCursorV1) -> None:
        request_id = cursor.pending_request_id
        if request_id is None:
            return
        ref = parse_product_request(parse_json(read_bounded(self.path('request-' + request_id + '.json'))))
        if (ref.workspace_id, ref.project_id, ref.thread_id, ref.review_store_id) != (
                cursor.workspace_id, cursor.project_id, cursor.thread_id, cursor.review_store_id):
            raise ProductError('CURSOR_IDENTITY_MISMATCH')
        data = parse_json(self.get(ref.command_digest))
        cls = BaselineCommand if ref.kind == 'baseline' else PlanCommand
        cmd = validate_model(cls, data) if ref.kind == 'baseline' else cls.model_validate(data)
        expected = self.selected_subject(cursor, ref.kind)
        if (cmd.request_id != request_id or cmd.project_id != cursor.project_id or cmd.subject_digest != expected
                or ref.kind != 'baseline' and cmd.kind != ref.kind):
            raise ProductError('SUBJECT_MISMATCH')
        if ref.kind == 'baseline':
            self.baseline.record_review(cmd, self.baseline.local_context(cursor.project_id))
        else:
            if ref.kind=='plan' and cmd.decision=='approve':self.require_scenario_coverage(cursor)
            reviews.record_review(self.reviews, cmd, self.reviews.local_context(), self.baseline)

    def observe(self, cursor: ProductCursorV1 | None) -> dict:
        self.verify()
        result = dict(project_id=self.binding.project.project_id, thread_id=self.binding.thread_id,
            workspace_id=self.binding.workspace_id, execution='disabled', execution_reason='WORKER_UNQUALIFIED',
            generation='not_started', blockers=[])
        if cursor is None:
            return {**result, 'stage': 'requirements_pending', 'blockers': ['REQUIREMENTS_REQUIRED']}
        cursor = self.check_cursor(cursor)
        observation = self.baseline.inspect(cursor.project_id, cursor.baseline_digest)
        if observation.project != self.binding.project or observation.snapshot != self.snapshot(cursor.baseline_digest):
            raise ProductError('STORE_IDENTITY_MISMATCH')
        review = observation.review
        plan = self.plan(cursor)
        assessment = reviews.assess_plan_review(self.reviews, self.baseline, plan.digest) if plan else None
        # Compose status from the same M0 observation used by M2-R; independent
        # stores are not an atomic execution authorization boundary.
        if assessment:
            review = assessment.baseline_review
        package = self.package(cursor)
        package_review = reviews.assess_package_review(self.reviews, self.baseline, package.digest) if package else None
        if package_review:
            # Use the review envelope's own consistent parent observation.
            assessment = package_review.plan_review
            review = package_review.baseline_review
        active = review.status == 'approved' and review.active_digest == cursor.baseline_digest
        blockers = [v.code for v in approval_blockers(observation.snapshot)]
        if not active:
            blockers.append('BASELINE_NOT_ACTIVE')
        result.update(baseline_digest=cursor.baseline_digest, baseline_review=review.model_dump(mode='json'),
            approval_blockers=[v.model_dump(mode='json') for v in approval_blockers(observation.snapshot)],
            stage='baseline_review_required' if review.status == 'pending' else 'baseline_blocked')
        if assessment:
            result.update(plan_digest=plan.digest, plan_review=assessment.model_dump(mode='json'))
            if isinstance(plan,SelectedPlanDraftV1):
                result.update(selection=plan.selection.model_dump(mode='json'),
                    selection_review='included_in_exact_plan_review',automation_eligible=False)
            blockers.extend(assessment.blockers)
            if active:
                result['stage'] = 'plan_review_required' if assessment.raw_status == 'pending' else 'plan_blocked'
            if assessment.plan_review_effective:
                result.update(stage='plan_reviewed', generation='pending')
                if isinstance(plan,SelectedPlanDraftV1):
                    result['generation']='blocked'
                    if package is None:
                        blockers.append('SELECTED_API_PACKAGE_REQUIRED')
        elif active:
            result['stage'] = 'scenarios_required'
            blockers.append('SCENARIO_PROPOSAL_REQUIRED')
        if package_review:
            result.update(package_digest=package.digest, package_review=package_review.model_dump(mode='json'),
                generation='candidate_registered', static_validation='m2_inventory_only', closure_status='unverified')
            blockers.extend(package_review.blockers)
            if assessment.plan_review_effective:
                result['stage'] = 'package_review_required' if package_review.raw_status == 'pending' else 'package_blocked'
            if package_review.package_review_effective:
                result.update(stage='package_reviewed', generation='candidate_reviewed')
        coverage=self.scenario_coverage(cursor,plan) if plan else None
        if coverage is not None:
            result['scenario_coverage']=coverage
            if not coverage['approval_eligible']:
                blockers.append('SCENARIO_COVERAGE_INCOMPLETE')
                if assessment and assessment.plan_review_effective:
                    result.update(stage='plan_blocked',generation='blocked')
        result['blockers'] = sorted(set(blockers))
        return result
