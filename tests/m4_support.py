"""Synthetic frozen subjects and real authority stores; no legacy imports."""
from pathlib import Path
import json
import copy
from uuid import uuid4, uuid5, UUID
from app.plan_contracts import parse_plan
from app.artifact_contracts import canonical_artifact_bytes
from app.core.artifact_policy import freeze_artifact_candidate
from app.baseline_contracts import BaselineSnapshotV1, ReviewCommandV1 as M0Command
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.core import package_review_service as reviews
from app.review_contracts import ReviewCommandV1


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


class Authorities:
    def __init__(self, root, reviewed=True):
        self.root = Path(root)
        self.fixture = json.loads((Path(__file__).parent/'fixtures/results/golden.json').read_text(encoding='utf-8'))
        self.subject = BaselineSnapshotV1.model_validate(self.fixture['baseline'])
        # The historical result golden intentionally has an unbuilt scenario. A
        # separate fully mapped synthetic package is needed for effective review.
        candidate=copy.deepcopy(self.fixture['package']);candidate.pop('digest')
        plan=parse_plan(wire(self.fixture['plan']))
        for disposition in candidate['manifest']['scenario_dispositions']:
            if disposition['status']=='unbuilt':
                scenario=next(s for s in plan.scenarios if s.scenario_id==disposition['scenario_id'])
                test=copy.deepcopy(candidate['manifest']['tests'][0])
                test['scenario_id']=scenario.scenario_id
                test['test_id']=str(uuid5(UUID(scenario.scenario_id),wire(['ats-test-v1',plan.project_id,test['test_key']]).decode()))
                for assertion in test['assertions']:assertion['criterion_id']=scenario.criterion_id
                candidate['manifest']['tests'].append(test)
                disposition.update(status='mapped',reason=None)
        package=freeze_artifact_candidate(wire(candidate),plan,self.subject)
        self.fixture['package']=json.loads(canonical_artifact_bytes(package))
        self.project = self.subject.project_id
        self.baseline = ReviewStore(self.root/'baseline.sqlite3')
        self.baseline.initialize(self.baseline.path)
        self.baseline.create_project(self.project, 'Synthetic operator')
        self.baseline.store_snapshot(self.subject)
        if reviewed:self.m0_decide('approve')
        self.packages = PackageReviewStore(self.root/'packages.sqlite3')
        reviews.initialize(self.packages, self.baseline, self.project, self.subject.digest)
        reviews.register_plan(self.packages, self.baseline, wire(self.fixture['plan']))
        reviews.register_package(self.packages, self.baseline, wire(self.fixture['package']))
        if reviewed:
            self.m2r_decide('plan', 'approve')
            self.m2r_decide('package', 'approve')

    def m0_decide(self, decision):
        view = self.baseline.inspect(self.project, self.subject.digest)
        command = M0Command(schema_version=1, project_id=self.project, subject_digest=self.subject.digest,
            decision=decision, reason='Synthetic authority fixture', request_id=str(uuid4()),
            expected_sequence=view.review.project_sequence)
        return self.baseline.record_review(command, self.baseline.local_context(self.project))

    def m2r_decide(self, kind, decision):
        command = ReviewCommandV1(schema_version=1, project_id=self.project, kind=kind,
            subject_digest=self.fixture[kind]['digest'], request_id=str(uuid4()),
            expected_sequence=self.packages.snapshot().sequence,
            expected_m0_sequence=self.baseline.inspect(self.project,self.subject.digest).review.project_sequence
                if decision == 'approve' else None, decision=decision, note='Synthetic authority fixture')
        return reviews.record_review(self.packages, command, self.packages.local_context(),
                                     self.baseline if decision == 'approve' else None)
