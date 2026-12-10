# infrastructure — 技术基础设施

[English](README.md) · [总体架构](../ARCHITECTURE.zh-CN.md)

实现存储、身份、授权和可观测性接口。

状态：仅边界文档，此处没有端口实现。本地持久化为 `apps/api/repositories/` 中的 SQLite 存储；工作台以单用户本地应用方式运行，没有身份、租户或授权层。

身份、授权策略与可观测性仍为设计目标，多用户部署前必须补齐。
