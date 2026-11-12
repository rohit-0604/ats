"""Compatibility entry for the previously qualified owned application profile.

Application-specific semantics live in the explicit adapter, not a generic engine.
"""
from app.adapters.realworld_discovery import (
    packet_digest, validate_inputs, prepare_view, review_application_api, load_review, validate_sessions, discover_application_api,
)
