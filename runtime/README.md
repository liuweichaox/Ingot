# runtime — Research execution

[简体中文](README.md) · [Architecture](../ARCHITECTURE.en.md)

Own execution attempts, checkpoints, resource accounting and isolation; never decide scientific truth.

Status: design only, not implemented.

## Planned capabilities

- `execution/`
- `scheduler/`
- `workers/`
- `sandbox/`
- `resources/`
- `checkpoint/`
- `distributed/`

Runtime checkpoints bind the run ID, task, attempt number, upstream artifact digests and current artifact digest, committed atomically with completion. Completed checkpoints in older databases without bindings are rejected; retain the original database and rerun using a new database. Digests do not authenticate against malicious tampering.

A trusted local operator may call `Runner.authorize_retry` after explicitly confirming that the old execution has stopped, recording the operator and reason. Recovery does not refund budget, execute tasks automatically, authenticate the operator, or detect worker liveness. Never use it on a live task.
