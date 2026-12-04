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
