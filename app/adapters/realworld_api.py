"""Pure RealWorld response adaptation. No requests, sessions, grants or approvals.

Pinned API contract: user.username identifies a member; user.token is private.
This adapter is intentionally separate from the qualified fixture role contract.
An application observation still needs its own reviewed scope and runtime admission.
"""
from __future__ import annotations

import re
from typing import Annotated

from pydantic import Field, StrictStr

from app.baseline_contracts import FrozenV1, M0Error, canonical_bytes, parse_json
from app.product_contracts import ProductError


class ExpectedRealWorldArticleV1(FrozenV1):
    """Independent synthetic expectations; slug must come from setup's response."""

    slug: Annotated[StrictStr, Field(pattern=r'^[A-Za-z0-9_-]{1,256}$')]
    title: Annotated[StrictStr, Field(min_length=1, max_length=512)]
    description: Annotated[StrictStr, Field(min_length=1, max_length=512)]
    body: Annotated[StrictStr, Field(min_length=1, max_length=8192)]
    author_username: Annotated[StrictStr, Field(pattern=r'^[A-Za-z0-9_-]{1,64}$')]


def _object(raw: bytes, envelope: str) -> dict:
    try:
        value = parse_json(raw, limit=65536)
    except M0Error:
        raise ProductError('REALWORLD_RESPONSE_INVALID') from None
    if type(value) is not dict or set(value) != {envelope} or type(value[envelope]) is not dict:
        raise ProductError('REALWORLD_RESPONSE_INVALID')
    return value[envelope]


def _public(value: dict, private_values: tuple[str, ...]) -> dict:
    # Reuse the existing encoded-value containment checks without importing legacy
    # config/auth/model routing. Only fixed scalar projections reach this function.
    from app.discovery_child import contains_private

    if (type(private_values) is not tuple or not 1 <= len(private_values) <= 8
            or any(type(item) is not str or not 16 <= len(item) <= 4096 for item in private_values)):
        raise ProductError('REALWORLD_PRIVATE_BINDING_INVALID')
    if contains_private(canonical_bytes(value), [{'header_value': item} for item in private_values]):
        raise ProductError('REALWORLD_PRIVATE_PROJECTION_DENIED')
    return value


def current_user_projection(raw: bytes, expected_username: str,
                            private_values: tuple[str, ...]) -> dict:
    """Validate the expected principal and export only username; no invented role.

    The source endpoint legitimately returns a newly signed user.token. It may
    equal the request token. Accept it only in that exact field, never export it,
    refresh the private session with it, or use it as authority. The caller must
    already have checked status, origin, request method, audience and byte limits.
    """
    _public({}, private_values)
    if type(expected_username) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', expected_username):
        raise ProductError('REALWORLD_IDENTITY_BINDING_INVALID')
    user = _object(raw, 'user')
    if (not {'username', 'email', 'bio', 'image', 'token'} <= user.keys()
            or not user.keys() <= {'id', 'username', 'email', 'bio', 'image', 'token'}
            or user['username'] != expected_username
            or type(user['email']) is not str or len(user['email']) > 320
            or type(user['token']) is not str
            or not re.fullmatch(r'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', user['token'])
            or not 32 <= len(user['token']) <= 4096
            or any(user[key] is not None and (type(user[key]) is not str or len(user[key]) > 2048)
                   for key in ('bio', 'image'))
            or 'id' in user and (type(user['id']) is not int or user['id'] <= 0)):
        raise ProductError('REALWORLD_IDENTITY_MISMATCH')
    # Scan all remaining fields for credential echoes. Only the protocol's exact
    # private token field is exempt, so dropping fields cannot hide an echo elsewhere.
    _public({key: value for key, value in user.items() if key != 'token'},
            private_values + (user['token'],))
    return _public({'username': user['username']}, private_values)


def article_projection(raw: bytes, expected: ExpectedRealWorldArticleV1,
                       private_values: tuple[str, ...]) -> dict:
    """Fixed actual projections plus independent mismatch results, never oracle repair.

    This checks retained content only. It proves neither article-creation status,
    rendered UI, B's mutation denial nor author cleanup. No criterion is marked passed.
    """
    _public({}, private_values)
    if not isinstance(expected, ExpectedRealWorldArticleV1):
        raise ProductError('REALWORLD_EXPECTATION_INVALID')
    article = _object(raw, 'article')
    required = {'slug', 'title', 'description', 'body', 'author', 'tagList',
                'createdAt', 'updatedAt', 'favorited', 'favoritesCount'}
    if set(article) != required or type(article['author']) is not dict:
        raise ProductError('REALWORLD_RESPONSE_INVALID')
    author = article['author']
    if (set(author) != {'username', 'bio', 'image', 'following'}
            or type(author['following']) is not bool
            or type(article['favorited']) is not bool
            or type(article['favoritesCount']) is not int or article['favoritesCount'] < 0
            or type(article['tagList']) is not list or len(article['tagList']) > 32
            or any(type(tag) is not str or len(tag) > 128 for tag in article['tagList'])
            or any(type(article[key]) is not str or len(article[key]) > limit
                   for key, limit in (('slug', 256), ('title', 512), ('description', 512),
                                      ('body', 8192), ('createdAt', 64), ('updatedAt', 64)))
            or type(author['username']) is not str or len(author['username']) > 64
            or any(author[key] is not None and (type(author[key]) is not str or len(author[key]) > 2048)
                   for key in ('bio', 'image'))):
        raise ProductError('REALWORLD_RESPONSE_INVALID')
    _public(article, private_values)
    projection = {key: article[key] for key in ('slug', 'title', 'description', 'body')}
    projection['author_username'] = author['username']
    expected_values = expected.model_dump(mode='json')
    mismatches = [key for key in expected_values if projection[key] != expected_values[key]]
    return {'projection': projection, 'mismatched_fields': mismatches,
            'matches_expected_content': not mismatches, 'criterion_pass_claimed': False,
            'browser_observed': False, 'ownership_denial_tested': False}
