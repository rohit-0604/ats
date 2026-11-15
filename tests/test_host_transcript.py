"""Common host support is shared; dataset and application-specific gates remain."""
import copy,unittest
from types import SimpleNamespace
from app.core.selected_api_results import host_transcript_issues
from app.adapters.realworld_results import host_issues as realworld
from app.adapters.vikunja_results import host_issues as vikunja


class HostTranscript(unittest.TestCase):
    def setUp(self):
        self.result=SimpleNamespace(pairs=[SimpleNamespace(final_outcome='passed',scenario_id='s',test_id='t')]);self.counts={'s':1}

    def test_each_pass_needs_exact_positive_host_support(self):
        valid={'calls':[dict(ordinal=1,scenario_id='s',checks=[{'passed':True}])]}
        self.assertEqual([],host_transcript_issues(valid,self.result,self.counts,13))
        for calls in [[],[dict(ordinal=1,scenario_id='s',checks=[])],[dict(ordinal=1,scenario_id='s',checks=[{'passed':False}])]]:
            self.assertIn('RUNNER_PASS_WITHOUT_HOST_SUPPORT:t',host_transcript_issues({'calls':calls},self.result,self.counts,13))

    def test_cap_and_order_are_parameterized_without_relaxation(self):
        r={'calls':[dict(ordinal=i+1,scenario_id=None,checks=[]) for i in range(14)]};none=SimpleNamespace(pairs=[])
        self.assertEqual(['HOST_TRANSCRIPT_INTEGRITY'],host_transcript_issues(r,none,{},13));self.assertEqual([],host_transcript_issues(r,none,{},14))
        r['calls'][1]['ordinal']=1
        self.assertEqual(['HOST_TRANSCRIPT_INTEGRITY'],host_transcript_issues(r,none,{},14))

    def test_domain_dataset_rules_are_still_distinct(self):
        r=dict(calls=[dict(ordinal=1,scenario_id='s',checks=[{'passed':True}])],final_dataset={'table_counts':{'User':2,'Article':0,'Comment':0,'Tag':0}})
        self.assertEqual([],realworld(r,self.result,self.counts))
        self.assertIn('FINAL_DATASET_CONFLICT',vikunja(r,self.result,self.counts))

    def test_vikunja_additional_failures_do_not_duplicate_integrity_issue(self):
        r=dict(calls=[dict(ordinal=7,scenario_id='s',checks=[{'passed':False}])],attempted_requests=2,uncertain_requests=[1])
        issues=vikunja(r,self.result,self.counts)
        self.assertEqual(['HOST_TRANSCRIPT_INTEGRITY','RUNNER_PASS_WITHOUT_HOST_SUPPORT:t','FINAL_DATASET_CONFLICT'],issues)
