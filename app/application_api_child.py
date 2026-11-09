"""Fixed API-only child. No browser, role guessing, session refresh or live fallback."""
from types import SimpleNamespace
import sys
import time

from app.application_api_contracts import ApplicationAPIReviewV1, ApplicationAPIScopeV1, ApplicationAPIClaimV1, ApplicationAPIResultV1
from app.baseline_contracts import canonical_bytes, parse_json, validate_model
from app.core.baseline_files import read_bounded, write_export
from app.core.product_workspace import ProductWorkspace
from app.core.realworld_api import current_user_projection, article_projection
from app.discovery_child import Observation, contains_private
from app.product_contracts import ApplicationOnboardingV1, ProductError


class ApplicationAPIObservation(Observation):
    def __init__(self,payload):
        self.review=validate_model(ApplicationAPIReviewV1,payload['review'])
        self.workspace=ProductWorkspace(payload['workspace_root'])
        self.onboarding=validate_model(ApplicationOnboardingV1,payload['onboarding'])
        self.scope=validate_model(ApplicationAPIScopeV1,payload['scope'])
        self.sessions={item['actor_ref']:item for item in payload['sessions']}
        self.actors={item.actor_ref:item for item in self.scope.actors}
        self.origins={item.target_ref:item.origin for item in self.onboarding.targets}
        self.rules={item.rule_id:item for item in self.scope.reads}
        self.deadline=payload['deadline_counter_ns']
        self.events=[];self.requests=0;self.bytes=0;self.context_count=0
        self.failure=None;self.current_rule=None;self.document_served=False
        self.private_values=tuple(item['header_value'][6:] for item in payload['sessions'])

    def decode_public_body(self,rule,body,content_type):
        if content_type!='application/json': raise ProductError('DISCOVERY_AUTHENTICATION_CHALLENGE')
        if rule.classification=='identity':
            result=current_user_projection(body,self.actors[rule.actor_ref].expected_subject,self.private_values)
            # Retain every observed response token privately for redaction, never
            # as the session used for requests. It can differ from the input JWT.
            response_token=parse_json(body)['user']['token']
            if response_token not in self.private_values: self.private_values+=(response_token,)
            return result
        if rule.classification!='api': raise ProductError('APPLICATION_API_SCOPE_INVALID')
        return article_projection(body,self.scope.expected_article,self.private_values)

    def verify(self,actor_ref):
        actor=self.actors[actor_ref]
        self.current_rule=self.rules[actor.identity_rule_id]
        result=self.get(self.rules[actor.identity_rule_id])
        if result!={'username':actor.expected_subject}: raise ProductError('DISCOVERY_IDENTITY_MISMATCH')
        self.event('identity',actor_ref,actor.identity_rule_id,'IDENTITY_VERIFIED',projection=result)

    def run(self):
        status='completed';code='APPLICATION_API_OBSERVED'
        try:
            for actor in self.scope.actors: self.verify(actor.actor_ref)
            for key in self.scope.visit_rule_ids:
                rule=self.rules[key];self.current_rule=rule
                self.verify(rule.actor_ref)
                self.current_rule=rule
                value=self.get(rule)
                projection={**value['projection'],'matches_expected_content':value['matches_expected_content'],
                            'mismatched_fields':','.join(value['mismatched_fields']),'criterion_pass_claimed':False}
                self.event('http',rule.actor_ref,rule.rule_id,'API_PROJECTION_OBSERVED',projection=projection)
                if not value['matches_expected_content']: code='APPLICATION_API_CONTENT_MISMATCH'
            self.remaining()
        except ProductError as error:
            self.deny(error.code,self.current_rule.actor_ref if self.current_rule else None,
                      self.current_rule.rule_id if self.current_rule else None)
            status='denied';code=self.failure
        except Exception:
            code='APPLICATION_API_RUNTIME_FAILED';status='failed';self.deny(code)
        return ApplicationAPIResultV1(schema_version=1,review_id=self.review.review_id,packet_digest=self.review.packet_digest,
            status=status,code=code,events=self.events,requests_sent=self.requests,response_bytes=self.bytes,browser_contexts=0,
            containment='pinned_loopback_http_api_only_no_browser_or_os_isolation',live_authority=True,criterion_pass_claimed=False,
            source_onboarding_ref=self.review.source_onboarding_ref,setup_receipt_ref=self.review.setup_receipt_ref)


def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576: return 2
        payload=parse_json(raw)
        from app.core.application_api_discovery import load_review,validate_sessions
        workspace=ProductWorkspace(payload['workspace_root'])
        supplied=validate_model(ApplicationAPIReviewV1,payload['review'])
        record,onboarding,scope,source,receipt=load_review(workspace,
            SimpleNamespace(project_id=supplied.project_id,baseline_digest=supplied.baseline_digest),supplied.review_id)
        claim=validate_model(ApplicationAPIClaimV1,parse_json(read_bounded(workspace.path('application-api-claim-'+record.review_id+'.json'))))
        if (canonical_bytes(record)!=canonical_bytes(supplied) or canonical_bytes(onboarding)!=canonical_bytes(payload['onboarding'])
                or canonical_bytes(scope)!=canonical_bytes(payload['scope']) or canonical_bytes(claim.review)!=canonical_bytes(record)
                or type(payload['deadline_counter_ns']) is not int or payload['deadline_counter_ns']!=claim.deadline_counter_ns):
            return 2
        validate_sessions(scope,payload['sessions'])
        write_export(workspace.path('application-api-launch-'+record.review_id+'.json'),canonical_bytes(claim))
        result=ApplicationAPIObservation(payload).run();output=canonical_bytes(result)
        if contains_private(output,payload['sessions']): return 2
        sys.stdout.buffer.write(output)
        return 0
    except Exception: return 2


if __name__=='__main__': sys.exit(main())
