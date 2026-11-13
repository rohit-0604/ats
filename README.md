# ATS - Autonomous Test System

ATS is a local testing-engineering workbench built around versioned requirements,
explicit review, bounded effects and retained evidence. A narrow real API lifecycle
and controlled failure/repair experiment are demonstrated. It is not production
qualified or an application-independent autonomous testing service.

**Start with [the active engineering state](docs/CURRENT_STATE.md).** It owns the
current objective, capability reality check, blockers and next acceptance test.
[Documentation index](docs/README.md) selects the binding contracts and evidence.

## Implemented product paths

- Source-backed RealWorld/Vikunja wire profiles and controlled offline adapter qualification.
- Provenance-aware context assembly, scoped retrieval and a frozen two-domain offline
  benchmark through existing V2 scenario routing. [Use and limits](docs/CONTEXT_ENGINEERING.md).
- Legacy runtime import quarantine before configuration, credentials or effects.
- Immutable requirements, scenario/package review and deterministic result mapping.
- One reviewed RealWorld API package: six passing tests, five passed criteria,
  two manual/UI HOLD criteria and two deferred criteria.
- One controlled three-cause diagnosis/unchanged-oracle repair experiment.
- A connected read-only operator console over the original persistent stores.
- Additive provider-neutral scenario routing with two controlled adapters, exact
  per-attempt grants, V2 accounting/custody and no-send restart/replay.

Routing failover is **offline qualification**, not real cross-provider availability
or model-quality evidence. Genuine integrations, operator write workflows, a second
unrelated application and production evidence trust remain incomplete.

## Local use

Legacy `main.py` is disabled. Use the supported product CLI below. The two
application descriptions do not authorize runtime execution. [Adapter scope](docs/APPLICATION_ADAPTERS.md).

With the existing qualified local Python environment:

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --help
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_routing.py -v
```

For the retained private project:

```powershell
.venv/Scripts/python.exe -B -m app.operator_console --workspace tmp/enterprise-20261109/realworld-project --port 8765
```

Open http://127.0.0.1:8765. [Console guide](docs/OPERATOR_CONSOLE.md).
The private workspace/evidence are excluded from source checkout. These commands
do not install dependencies or start a target/provider. A tested clean-machine
install/lock strategy is still required; the legacy requirements file is incomplete.

## Safety and release status

The separate legacy `main.py`, dashboard/HITL and generated host runner have open
high-risk findings: [F01/F02/F03/F04/F11/F12](docs/AUDIT_FINDINGS.md). They are not the
supported product entry points and must not be exposed as a hosted service.
No production security, CI, portability, full accessibility or general model-quality
claim is made. Secrets, runtime stores and generated artifacts stay outside Git.

[M0-M5 contracts](docs/README.md#binding-contracts) and all19accepted capability owners
remain binding. Reviews, grants and cost holds are not reset by routing or cleanup.
No publication/deployment occurs as part of this engineering reset.

## Historical material

The former1675-line legacy README, accumulated handoffs and removed UI qualification
artifacts are preserved in a verified local recovery archive; see the
[consolidation record](docs/history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md#2026-11-12-recoverable-consolidation).
Historical observations and approvals retain their original scope; they do not
authorize another model or target operation.
