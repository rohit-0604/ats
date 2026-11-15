"""Qualification cannot relabel missing, wrong-package or failed worker modes."""
import copy,unittest
from app.adapters.vikunja_runtime import verify_worker_record
from app.product_contracts import ProductError


class VikunjaWorkerRecords(unittest.TestCase):
    def test_success_requires_all_twelve_requests_and_every_native_test(self):
        good=dict(mode='qualify_good',requests=12,exit={'code':0},report={'stats':{'expected':6}},protocol_failed=False)
        verify_worker_record('good',good,6)
        for key,value in [('requests',11),('exit',{'code':1}),('report',{'stats':{'expected':5}}),('protocol_failed',True)]:
            bad=copy.deepcopy(good);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ProductError):verify_worker_record('good',bad,6)

    def test_type_failure_and_interruption_require_actual_negative_results(self):
        fail=dict(mode='qualify_fail',requests=5,exit={'code':1},report={'stats':{'unexpected':1}})
        verify_worker_record('fail',fail,6)
        with self.assertRaises(ProductError):verify_worker_record('fail',dict(fail,exit={'code':0}),6)
        interrupted=dict(mode='qualify_interrupted',requests=8,interrupted=True,exit={'code':None})
        verify_worker_record('interrupted',interrupted,6)
        with self.assertRaises(ProductError):verify_worker_record('interrupted',dict(interrupted,interrupted=False),6)
