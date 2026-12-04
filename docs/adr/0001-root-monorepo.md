# ADR 0001 — Root-level modular monorepo / 根级模块化单仓库

Accepted design / 已确定设计

Use eight root-level subsystem directories with inward dependencies and optional future namespaced packages. Reject root src/ingot and premature microservices. Keep scientific policy separate from computation and execution. / 八大核心子系统直接位于根目录，向内依赖，未来按需采用命名空间包。拒绝根级 src/ingot 及过早微服务化。科学策略与计算、执行分离。

Revisit only with concrete evidence of boundary, scaling or dependency problems. / 仅在有实际边界、扩容或依赖问题证据时重新评估。
