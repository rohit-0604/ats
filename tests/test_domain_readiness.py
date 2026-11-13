"""Readiness review counterexamples, isolated from the new evaluation labels."""
import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from app.domain_contracts import DomainAtomV1,DomainObservationV1,DomainEvidenceV1,DomainProposalV1,DomainClaimV1,DomainAssessmentPolicyV1
from app.core.domain_assessment import assess_domain
from app.core.domain_understanding import DomainUnderstanding
from app.core.domain_evidence import deterministic_proposal
from app.core.context_engineering import assemble_context
from app.generation_contracts import GenerationError
from app.plan_contracts import PlanError
from domain_support import atom,make_task

DIGEST='sha256:'+'0'*64
ID='00000000-0000-4000-8000-000000000001'


def observation(key,kind,subject,predicate,obj,quote,negative=False):
    return DomainObservationV1(observation_id=key,atom=atom(kind,subject,predicate,obj,negative),source_id='source',selector='/',quote=quote,witness_ids=['w_a'],extraction='documented_sentence')


def proposal(claim):
    return DomainProposalV1(schema_version=1,task_id=ID,task_binding_digest=DIGEST,manifest_digest=DIGEST,application_id='review-fixture',build_digest=None,claims=[claim])


def evidence(rows):return DomainEvidenceV1(schema_version=1,task_id=ID,manifest_digest=DIGEST,witnesses={},observations=rows,limitations=[])


class ReviewCounterexamples(unittest.TestCase):
    def test_documented_fact_is_not_correct_unknown_abstention(self):
        known=observation('o_a','actor','editor','role','staff','Actor editor is a staff.')
        claim=DomainClaimV1(claim_id='unknown_role',atom=atom('actor','editor','role','unknown'),epistemic='unknown',supporting_observation_ids=[],conflicting_observation_ids=[],
            missing_evidence=['Role evidence is claimed absent.'],reasoning='Unsupported abstention must not earn precision.',confidence_provenance='model_self_report')
        policy=dict(schema_version=1,provenance='Independent development counterexample',obligations=[dict(obligation_id='known_role',atom=known.atom.model_dump(mode='json'),epistemic='explicit',supporting_quotes=[known.quote],conflicting_quotes=[])])
        result=assess_domain(proposal(claim),evidence([known]),policy)
        self.assertEqual('rejected',result['status']);self.assertEqual(0,result['abstentions_correct'])

    def test_inference_cannot_hide_direct_conflicting_evidence(self):
        a=observation('o_a','actor','editor','role','staff','The editor is staff.')
        b=observation('o_b','workflow','publish','requires','review','Publication requires review.')
        opposite=observation('o_c','permission','editor','may','delete reports','Editors cannot delete reports.',True)
        target=atom('permission','editor','may','delete reports')
        claim=DomainClaimV1(claim_id='bad_inference',atom=target,epistemic='inferred',supporting_observation_ids=['o_a','o_b'],conflicting_observation_ids=[],missing_evidence=[],
            reasoning='A reviewed inference label cannot erase an explicit denial.',confidence_provenance='model_self_report')
        policy=dict(schema_version=1,provenance='Deliberately flawed inference inventory',obligations=[dict(obligation_id='inference',atom=target,epistemic='inferred',supporting_quotes=[a.quote,b.quote],conflicting_quotes=[])])
        self.assertEqual('rejected',assess_domain(proposal(claim),evidence([a,b,opposite]),policy)['status'])

    def test_duplicate_inference_premises_do_not_count_as_multiple_observations(self):
        with self.assertRaises((PlanError,GenerationError)):
            DomainAssessmentPolicyV1.model_validate(dict(schema_version=1,provenance='Duplicated quote is not independent support',obligations=[
                dict(obligation_id='duplicate',atom=atom('workflow','a','requires','b'),epistemic='inferred',supporting_quotes=['same quote','same quote'],conflicting_quotes=[])]))

    def fixture(self,source=None,policy=None):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        data=make_task(Path(temp.name),source=source,policy=policy);domain=DomainUnderstanding(data['workspace'])
        manifest=assemble_context(data['workspace'].baseline,data['request'],data['tasks'].documents(data['request']),workspace=data['workspace'])
        return data,domain,manifest,domain.evidence(manifest)

    def test_json_identifier_witness_resolves_the_actual_binding_container(self):
        policy=dict(schema_version=1,provenance='No inferred purpose in this source',obligations=[dict(obligation_id='purpose',atom=atom('purpose','application','purpose','unknown'),epistemic='unknown',supporting_quotes=[],conflicting_quotes=[])])
        source={'aaa_noise':'string','bindings':[{'key':'widget','kind':'resource','scalar':'string'}]}
        _,_,_,data=self.fixture(source,policy)
        row=next(o for o in data.observations if o.atom.subject=='widget')
        self.assertEqual('/bindings/0',row.selector)
        self.assertIn('"key":"widget"',row.quote)
        self.assertNotIn('aaa_noise',row.quote)

    def test_recognized_sensitive_receipt_identity_is_denied_before_publication(self):
        _,domain,manifest,data=self.fixture()
        with self.assertRaises(GenerationError) as error:
            domain.assess(manifest,data,deterministic_proposal(manifest,data),origin='controlled_ai_response',model_identity={'trace_note':'password: SYNTHETIC_RECEIPT_LEAK'})
        self.assertEqual('CONTEXT_SECRET_DENIED',error.exception.code)

    def test_advisory_cannot_reuse_an_obsolete_evidence_assessment(self):
        data,domain,manifest,old=self.fixture()
        result=domain.prepare(data['request'])
        decisions={c['claim_id']:('needs_evidence' if c['epistemic']=='unknown' else 'accept_advisory') for c in result['proposal']['claims']}
        domain.adjudicate(result['proposal_digest'],result['assessment_digest'],decisions,'Temporary fixture advisory review only',data['workspace'].reviews.local_context())
        from app.core.domain_evidence import extract_evidence
        def changed(*args):
            fresh=extract_evidence(*args)
            return fresh.model_copy(update={'observations':tuple(o.model_copy(update={'observation_id':o.observation_id+'_v2'}) for o in fresh.observations)})
        with patch('app.core.domain_understanding.extract_evidence',side_effect=changed),self.assertRaises(GenerationError) as error:
            domain.advisory(result['proposal_digest'])
        self.assertEqual('DOMAIN_EVIDENCE_CHANGED',error.exception.code)
