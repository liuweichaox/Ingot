# domains — 领域扩展

[English](README.md) · [总体架构](../ARCHITECTURE.zh-CN.md)

通过接口提供领域约束、语义和验证方法。

状态：工业实验数据、批次留出及批次内描述性相关性检查已有初始实现；真实工业验收待完成。

## 计划能力

- `industrial/`
- `biology/`
- `biomanufacturing/`
- `chemistry/`
- `materials/`
- `physics/`

工业扩展还提供仅训练集拟合的线性回归、逐留出批次误差及训练均值基线对照。该能力仅用于历史数据描述性评估，不代表前瞻性工业验收。

工业可行性检查支持带声明单位的命名参数、闭区间边界、线性联合约束、固定成本及相对参考点的变更成本与预算。联合约束系数须由领域专家按兼容单位提供。可行性不等于安全认证或实验审批。

有界 Pareto 网格搜索结合声明的工业约束、调用方提供的线性预测目标及成本最小化，拒绝边际外推并保留非支配权衡方案。代理模型溯源为调用方声明，未经独立核验；网格最多 2000 个点。

初始筛选工作流串联批次关联、仅训练集回归、逐批次误差准入及受约束 Pareto 搜索，支持单预测变量、多响应目标，记录阻断原因及内容摘要；尚未集成实验审批和反馈。

工业实验适配器将通过筛选的单响应候选方案转换为仅供审查的提案，复用本地审查及反馈收集，并比较测量值与预测值。声明未经身份认证；批次感知训练数据更新及科研周期集成仍待完成。

工业科研状态仅将已审查的完成观测追加至训练集，保留失败轮次元数据及预算记录，并在重复使用历史留出集作为新确认前停止。新留出批次登记与科研周期持久化仍待完成。

新留出集登记支持恢复暂停的工业科研状态，要求实验、批次及样本标识互不重叠，测量列及声明来源类型一致。退役留出集进入历史训练集并保留划分引用。独立性及新鲜性仍为声明；持久化与 CLI 尚未实现。

工业科研本地检查点支持版本化 JSON 保存与恢复、禁止覆盖、读取大小限制、内容摘要及结构检查。不提供身份认证、事务保证或防回滚能力。

`ingot industrial` CLI 提供 `init`、`screen`、`propose`、`review`、`feedback`、`renew` 和 `status`，各命令可通过 `--help` 查看参数。反馈根据同一检查点、规格、模式、候选索引及协议重建提案，审查摘要必须匹配。输出禁止覆盖；本地检查点不能防止回滚或并发分叉。

### 两轮合成工业科研示例
在仓库根目录执行 `uv sync --locked`，再执行 `uv run --locked python examples/industrial/demo.py --output industrial-demo-output`。输出目录必须不存在。示例使用 `demo-schema.json`，不修改原有多变量模式。预期最终状态为 `round_limit`，完成两轮，预算 10 中消耗 6。全部测量和审查均为合成测试，不代表真实工业验证。通过 `uv run --locked ingot industrial status --state industrial-demo-output/state-2.json` 查询最终状态。

### 多变量持续科研示例

在仓库根目录运行 `uv run --locked python examples/industrial/multivariate_demo.py --output multivariate-demo-output`，输出目录必须不存在。示例采用合成数据、单响应、`axes` 多变量网格及冻结协议，完成两轮科研并归档证据。使用 `uv run --locked ingot industrial replay-history --state multivariate-demo-output/state-2.json --evidence-dir multivariate-demo-output/evidence` 重放历史。不涉及真实设备执行或工业验收。
