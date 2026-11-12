"""Compatibility entry for the explicitly qualified owned application profile.

This family is not a generic worker. New applications use application_adapters;
its offline profiles cannot obtain execution authority from this entry point.
"""
from app.adapters.realworld_execution import (
    APIExecution, IMAGE, ROOT, _Run, asset_digest, docker, file_digest,
    verify_qualification_evidence,
)
