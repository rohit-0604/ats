"""Compatibility entry for the previously qualified owned application profile.

Application-specific semantics live in the explicit adapter, not a generic engine.
"""
from app.adapters.realworld_diagnosis import (
    DELETE_TEST, oracle_context, store_report, DiagnosisService,
)
