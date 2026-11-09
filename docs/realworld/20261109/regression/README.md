# RealWorld integration regression evidence

These are exact nonsecret copies of the frozen integration run. **640 tests executed,
two failures, zero errors/skips**, 1696.672 s wall. Two disjoint inventoried groups;
all original 604 IDs preserved; 172 source/test/example hashes unchanged. No clean
full regression is claimed. All blocked external-connect/provider-file-open counters
were zero. See complete inventories, shard logs/summaries and artifact hashes here.

The two failures are the existing out-of-scope browser status and slow-header deadline
classification cases. They are unresolved. Concurrent timing interference is a
hypothesis only. No test assertion/budget was changed. After the concurrent workers
stopped, the unchanged scoped module separately passed 24 tests in 106.766 s (108.265 s
elapsed). Its complete log/summary are also preserved here. This does not erase the
failed full result or qualify SPA/release.

An earlier interrupted full attempt remains in the ignored original
`tmp/realworld-integration-20261109/full-regression/`; it is not a passing run.
No new tests were run during checkpointing. These files contain no runtime sessions,
database data, raw HTTP responses, credentials or build outputs.

The three output logs are stored as `*-output.txt` to avoid the repository-wide
`*.log` exclusion. Their bytes are unchanged; `artifact-hashes.json` binds the copies.

The original failing shard output includes trailing space on its test-progress line
299. This is intentionally preserved with the exact failed-run bytes. The checkpoint
whitespace review found no source/test whitespace issue.
