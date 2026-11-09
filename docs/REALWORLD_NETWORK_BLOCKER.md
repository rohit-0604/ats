# RealWorld networking blocker and next bounded task

The pinned API server listened inside the container on its internal-only Docker
network, but the configured `127.0.0.1:43000 -> 3000` port publication did not work.
Docker retained the requested HostConfig mapping while actual published ports were
empty; host TCP was unreachable. This is reproduced on this host, not a universal
Docker claim. [Actual evidence](realworld/20261109/runtime-network-stop.json).

The exact container is stopped. Empty SQLite is integrity-ok; no seed claim/session
file exists. Container, both volumes, network and built image are preserved. Zero
application HTTP/seed requests and zero ATS owned-API admissions occurred. No further
Docker investigation or changes are authorized in this checkpoint-only session.

A revised, independently reviewed network topology is required before host-side ATS
observation. The smallest next task is to prepare and independently review that exact
local ingress topology while preserving destination/method policy, actor separation,
finite limits and outbound restrictions. Do not silently switch to normal bridge or
host networking, restart the exclusive-create bootstrap on its existing database,
reset/delete/recreate resources, or use a public demo. No specific replacement has
been implemented or qualified.

Before executing an amended setup, obtain approval for its exact files/digest,
resource inventory and effects. Preserve the original approved
[setup closure](realworld/20261109/setup-review.json) and empty volumes. Only after
successful authorized setup may the existing eight-request seed supply the actual
slug/independent receipt for separate exact API operator admission and at most six
GETs. SPA has its own transport/security/M5 gate after authentic API success. No model
call, generated execution, M1 approval, deployment or push is authorized here.
