"""Pure pinned RealWorld response semantics; no actual application or credentials."""
import base64
import copy
import json
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.core.realworld_api import (
    ExpectedRealWorldArticleV1, article_projection, current_user_projection,
)
from app.product_contracts import ProductError


class RealWorldAPITests(unittest.TestCase):
    def setUp(self):
        self.token = 'fake_header.fake_payload_0123456789.fake_signature_0123456789'
        self.other = 'other_header.other_payload_0123456789.other_signature_0123456789'
        self.private = (self.token, self.other)
        self.user = dict(user=dict(id=1, username='ats_member_a', email='member-a@example.invalid',
                                   bio=None, image=None, token=self.token))
        self.expected = ExpectedRealWorldArticleV1(slug='returned-slug-123', title='Synthetic title',
            description='Synthetic description', body='Synthetic body', author_username='ats_member_a')
        self.article = dict(article=dict(slug='returned-slug-123', title='Synthetic title',
            description='Synthetic description', body='Synthetic body',
            author=dict(username='ats_member_a', bio=None, image=None, following=False),
            tagList=['ats-synthetic'], createdAt='2026-11-09T00:00:00Z',
            updatedAt='2026-11-09T00:00:00Z', favorited=False, favoritesCount=0))

    def raw(self, value):
        return json.dumps(value).encode('utf-8')

    def test_username_identity_needs_no_invented_role_and_never_exports_token_or_email(self):
        result = current_user_projection(self.raw(self.user), 'ats_member_a', self.private)
        self.assertEqual({'username': 'ats_member_a'}, result)
        self.assertNotIn(self.token, json.dumps(result))
        self.assertNotIn('email', result)
        self.assertNotIn('role', result)

    def test_newly_signed_token_is_not_adopted_or_exported(self):
        self.user['user']['token'] = 'new_header.new_payload_0123456789.new_signature_0123456789'
        self.assertEqual({'username': 'ats_member_a'},
            current_user_projection(self.raw(self.user), 'ats_member_a', self.private))
        self.assertEqual(self.token, self.private[0])

    def test_wrong_actor_no_guest_or_role_fallback(self):
        for username in ('ats_member_b', None, True):
            self.user['user']['username'] = username
            with self.assertRaises(ProductError) as caught:
                current_user_projection(self.raw(self.user), 'ats_member_a', self.private)
            self.assertEqual('REALWORLD_IDENTITY_MISMATCH', caught.exception.code)

    def test_unknown_identity_field_and_invalid_id_reject(self):
        for field, value in [('role', 'member'), ('id', True), ('id', 0), ('token', 'not-a-jwt')]:
            user = copy.deepcopy(self.user); user['user'][field] = value
            with self.assertRaises(ProductError):
                current_user_projection(self.raw(user), 'ats_member_a', self.private)

    def test_token_only_exemption_cannot_hide_echo_in_bio_or_image(self):
        for key in ('bio', 'image'):
            self.user['user'][key] = self.token
            with self.assertRaises(ProductError) as caught:
                current_user_projection(self.raw(self.user), 'ats_member_a', self.private)
            self.assertEqual('REALWORLD_PRIVATE_PROJECTION_DENIED', caught.exception.code)
            self.assertNotIn(self.token, str(caught.exception))
            self.user['user'][key] = None

    def test_exact_article_content_has_no_ui_or_authorization_pass_claim(self):
        result = article_projection(self.raw(self.article), self.expected, self.private)
        self.assertTrue(result['matches_expected_content'])
        self.assertEqual([], result['mismatched_fields'])
        self.assertEqual(self.expected.model_dump(), result['projection'])
        for key in ('criterion_pass_claimed', 'browser_observed', 'ownership_denial_tested'):
            self.assertFalse(result[key])

    def test_mismatch_retains_actual_and_expected_without_oracle_correction(self):
        before = self.expected.model_dump()
        self.article['article']['body'] = 'Wrong body'
        result = article_projection(self.raw(self.article), self.expected, self.private)
        self.assertFalse(result['matches_expected_content'])
        self.assertEqual(['body'], result['mismatched_fields'])
        self.assertEqual('Wrong body', result['projection']['body'])
        self.assertEqual(before, self.expected.model_dump())

    def test_wrong_slug_and_author_are_reported_without_navigation(self):
        self.article['article']['slug'] = 'different-returned-slug'
        self.article['article']['author']['username'] = 'ats_member_b'
        result = article_projection(self.raw(self.article), self.expected, self.private)
        self.assertEqual(['slug', 'author_username'], result['mismatched_fields'])

    def test_article_private_echo_denies_raw_and_encoded_forms(self):
        for value in (self.token, self.other, base64.b64encode(self.token.encode()).decode(),
                      self.token.encode().hex()):
            self.article['article']['body'] = value
            with self.assertRaises(ProductError) as caught:
                article_projection(self.raw(self.article), self.expected, self.private)
            self.assertEqual('REALWORLD_PRIVATE_PROJECTION_DENIED', caught.exception.code)

    def test_ignored_article_fields_cannot_hide_private_echo(self):
        self.article['article']['author']['bio'] = self.token
        with self.assertRaises(ProductError):
            article_projection(self.raw(self.article), self.expected, self.private)

    def test_unknown_token_fields_and_non_scalar_values_reject(self):
        for field, value in [('token', self.token), ('body', {'text': 'Synthetic body'}),
                             ('favoritesCount', True), ('tagList', ['x'] * 33)]:
            article = copy.deepcopy(self.article); article['article'][field] = value
            with self.assertRaises(ProductError):
                article_projection(self.raw(article), self.expected, self.private)

    def test_malformed_duplicate_oversized_error_and_html_bodies_reject_without_echo(self):
        for raw in (b'{"user":{},"user":{}}', b'<html>login</html>', b'{"errors":{"token":["invalid"]}}',
                    b' ' * 65537, b'\xff'):
            with self.assertRaises(ProductError) as caught:
                current_user_projection(raw, 'ats_member_a', self.private)
            self.assertEqual('REALWORLD_RESPONSE_INVALID', caught.exception.code)
            self.assertNotIn(self.token, str(caught.exception))

    def test_private_bindings_required_and_expected_slug_never_accepts_url_or_template(self):
        for private in ((), ('short',), [self.token]):
            with self.assertRaises(ProductError):
                current_user_projection(self.raw(self.user), 'ats_member_a', private)
        for slug in ('https://example.invalid/article', '../escape', '{slug}', 'slug?other=1'):
            with self.assertRaises(ValidationError):
                ExpectedRealWorldArticleV1(**{**self.expected.model_dump(), 'slug': slug})

    def test_no_network_filesystem_browser_or_authority_effects(self):
        with patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')), \
             patch('builtins.open', side_effect=AssertionError('FILESYSTEM_FORBIDDEN')):
            current_user_projection(self.raw(self.user), 'ats_member_a', self.private)
            article_projection(self.raw(self.article), self.expected, self.private)


if __name__ == '__main__':
    unittest.main()
