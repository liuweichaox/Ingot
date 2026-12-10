# runtime — Research execution

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Own execution attempts, checkpoints, resource accounting and isolation; never decide scientific truth.

Implemented: a single-process local runner over an explicit allowlisted registry, with a validated plan, bounded task attempts, atomic SQLite checkpoints and an append-only campaign journal that commits one successor per state.

Runtime checkpoints bind the run ID, task, attempt number, upstream artifact digests and current artifact digest, committed atomically with completion. Completed checkpoints in older databases without bindings are rejected; retain the original database and rerun using a new database. Digests do not authenticate against malicious tampering.

A trusted local operator may call `Runner.authorize_retry` after explicitly confirming that the old execution has stopped, recording the operator and reason. Recovery does not refund budget, execute tasks automatically, authenticate the operator, or detect worker liveness. Never use it on a live task.

Only trusted, explicitly registered handlers may run. There is no sandbox, worker isolation or distributed scheduler; untrusted code must not be executed here.
