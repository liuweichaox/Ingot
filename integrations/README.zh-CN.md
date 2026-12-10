# integrations — 外部系统接入

[English](README.md) · [总体架构](../ARCHITECTURE.zh-CN.md)

适配外部数据源与经核实的反馈；不自动控制设备。

状态：仅边界文档，尚未实现任何适配器。数据通过工作台 CSV 导入与 `domains/industrial/` 的本地原始来源留存进入；测量通过经复核的实验反馈进入。

仪器、LIMS、ELN 与数据库集成仍为设计目标。当前不连接任何外部系统，也不控制任何设备。
