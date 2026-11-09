# Independent scoped coverage review

2026-11-09. Separate read-only Codex reviewer `first_call_security_review`; no human
audit or FIT-03 completion is claimed. No edits, review decisions, credentials,
network or model calls were performed by the reviewer.

Scope: the new numeric coverage planner, covered-scenario preview/validation methods,
immutable workspace inventory/mapping bindings, product approval/replay guards,
CLI commands, focused tests and actual operator candidate.

Initial verdict was **HOLD**. Two pure counterexamples were reproduced before any
inventory or revised proposal was registered in the actual workspace:

1. Initial `invalid_values=[0]` produced four cases yet appeared eligible, omitting 6.
2. `unit_value=1, retained_total=2` passed loose numeric-occurrence witnesses and
   generated expectations contradicting the unchanged baseline oracle.

Corrections require both immediately outside boundaries, exact invalid/range numeric
witness sets, a unique unit-value intersection between valid preconditions/oracle,
and exact retained-value witnesses in both invalid preconditions and oracle. Input
field terms must occur in source actions. The profile refuses unsupported/ambiguous
prose rather than inventing field semantics. Explicit plus implicit reuse of a single
scenario for multiple cases is also refused. The alternate-domain test's invalid
oracle was corrected to its own synthetic 6/42 facts, rather than the old cart text.
Permanent regressions cover both reproduced defects and the ambiguous-unit variant.

Independent recheck: omission now returns `COVERAGE_BOUNDARIES_MISSING`; the wrong-unit
case returns `COVERAGE_FACT_NOT_WITNESSED`; scenario reuse returns
`COVERAGE_MAPPING_MISMATCH`. Final code verdict: **scoped GO** for the explicit
operator-declared integer/linear-total profile. It is not arbitrary natural-language
understanding or a universal semantic guarantee. Existing graph/cursor/M0-M5 contracts,
native ledger, transport and original request preparation remain unchanged.

The reviewer separately read the actual saved candidate/inventory and compared them
with the **original pre-inference evaluation set and approved baseline**. Verdict:
the **operator-authored** revision is suitable for explicit M1 human review:

- 5/5 authored behaviors, 4/4 boundary cases, both valid/invalid branches.
- Correct totals 1/1999, 2/3998, 5/9995; 0/6 validate and retain 2/3998.
- Unit-price invariance explicit in all five cases; exact criterion oracles preserved.
- No duplicate/unmapped scenarios; UI explicitly unresolved, with no invented
  navigation, controls or selectors.
- Revised digest `31d9db02300767a29440956e9b62371a7eb8dc488a34fb1c2c3b5ecc1a976e8d`.
- Actual review-store observation: original and revised plans are both **pending**.
  No approval or rejection, execution authority or new native allocation was created.

The reviewer confirmed honest provenance and zero new model calls. This improves the
candidate through operator decomposition; the original model result remains 2/5.
The 6931-byte fresh-wire preview is local only, not an admitted or evaluated request.
