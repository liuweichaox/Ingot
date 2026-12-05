# runtime — 科研运行时

[English](README.en.md) · [总体架构](../ARCHITECTURE.md)

拥有执行尝试、检查点、资源计量与隔离；不判断科学真伪。

状态：仅设计，尚未实现。

## 计划能力

- `execution/`
- `scheduler/`
- `workers/`
- `sandbox/`
- `resources/`
- `checkpoint/`
- `distributed/`

运行时检查点绑定运行标识、任务、尝试编号、上游产物摘要和当前产物摘要，并与完成状态一起事务提交。旧数据库中没有绑定的已完成检查点将拒绝复用；请保留原数据库并使用新数据库重新执行。摘要不提供恶意篡改认证。
