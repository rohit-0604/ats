"""Compatibility entry for the existing, explicitly scoped diagnostic batch."""
from app.adapters.realworld_diagnostic_trials import (
    DiagnosticTrials, _DiagnosticBatch, WORKER, ORIGINAL, MUTANT, ROUTE, IMAGE,
    BASELINE_PACKET, probe_digest, validate_worker_report,
)
