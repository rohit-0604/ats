# Recorded full regression: immutable evidence bundle

This bundle is a byte-for-byte copy of the reviewed, nonsecret passing-run evidence
from `tmp/discovery-20261109/qualification-regression`. The checkpoint verified it
without rerunning tests. Runtime workspaces, databases, sessions, secrets and unrelated
temporary files are excluded. The original evidence remains in place.

[Final verification record](../verification-final.json) is authoritative for the
recorded result: **604 passed, zero failures/errors/skips, 572.917 s wall**. Two
isolated module groups each ran 302 distinct test IDs, in 571.106 s and 397.152 s.
The union equals ordinary unittest discovery exactly once. All **158 frozen
source/test/example SHA-256 values still match** the checkpoint's source files.

| Evidence | Role / recorded SHA-256 where externally pinned |
| --- | --- |
| [frozen-source-hashes.json](frozen-source-hashes.json) | Exact 158-file source inventory; `b7661b467c76f0c25f18ee4dd8f945c062a86493a56393c509a2adb6549892b5` |
| [complete-inventory.json](complete-inventory.json) | Exact 604 distinct test IDs; `8beaa99f70140a36a62b85837a14b734c8d5098652070ee11395b4c82046b67c` |
| [shard-0-inventory.json](shard-0-inventory.json), [shard-1-inventory.json](shard-1-inventory.json) | Disjoint 302-ID groups; their union is the complete inventory |
| [shard-0-summary.json](shard-0-summary.json), [shard-1-summary.json](shard-1-summary.json), [summary.json](summary.json) | Original per-group/combined result records |
| [shard-0.log.txt](shard-0.log.txt) | Complete passing log, unchanged bytes, `.txt` suffix for reviewed documentation; `dccd64ba02527052964e55e945fcfbb92aa50e93e26a17bdef696968544dc61e` |
| [shard-1.log.txt](shard-1.log.txt) | Complete passing log; `dc86da0b779967a67a51e672728076ac3dc4630b76adf733314f1d6546e20b9e` |
| [run_qualification_regression.py.txt](run_qualification_regression.py.txt), [run_unittest_shard.py.txt](run_unittest_shard.py.txt) | Reviewed original local driver source, archived as text; not a new test gate or executable entry point |

The archived drivers assume their original `tmp/discovery-20261109` location and an
absent output directory. Do not run the archives directly, overwrite the existing
evidence or rerun this suite for handoff. They record how the historical invocation
was performed. A future authorized run needs its own artifact location and inventory.

These logs contain test names/results and two nonsecret C38 timing observations;
they contain no raw provider/session values. Bounded credential-pattern scanning
and JSON validation passed before checkpoint staging. Earlier failed/interrupted
runs remain separately local and are described accurately in the
[verification](../../../../SCOPED_DISCOVERY_VERIFICATION.md); they are not passing
evidence. This result does not establish real-target/SPA/network/OS qualification,
human audit, generated execution, model quality or product/release completion.
