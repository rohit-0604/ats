"""Compatibility entry for the previously qualified owned application profile.

Application-specific semantics live in the explicit adapter, not a generic engine.
"""
from app.adapters.realworld_api import (
    ExpectedRealWorldArticleV1, _object, _public, current_user_projection, article_projection,
)
