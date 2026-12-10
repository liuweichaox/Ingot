# ADR 0001 — Root-level modular monorepo

[简体中文](0001-root-monorepo.zh-CN.md)

Accepted design.

Use eight root-level subsystem directories with inward dependencies and optional future namespaced packages. Reject root `src/ingot` and premature microservices. Keep scientific policy separate from computation and execution.

Revisit only with concrete evidence of boundary, scaling or dependency problems.
