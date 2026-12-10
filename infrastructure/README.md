# infrastructure — Technical adapters

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Implement storage, identity, authorization and telemetry ports.

Status: boundary documentation only; no port implementation lives here. Local persistence is the SQLite store in `apps/api/repositories/`, and the workbench runs as a single-user local application with no identity, tenancy or authorization layer.

Identity, authorization policy and telemetry remain design goals and are required before any multi-user deployment.
