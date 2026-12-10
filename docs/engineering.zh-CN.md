# 工程规范

[English](engineering.md)

- 阅读双语架构文档并保持同步。
- 保持根级子系统及向内依赖，不恢复根级 `src/ingot`。
- 实现有测试的纵向切片，不堆砌空能力或虚构结果。
- 科学计算独立于大模型与数据库，强制契约及科学测试。
- 保留溯源、不确定性、反证和限制；相关不等于因果。
- 重大实验人工审批，不自动控制设备。
- 不提交密钥或机密数据。
- 报告实际验证，区分规划与实现。

- 工业研发是唯一产品范围，优先完成原定阶段验收，以实际工业科研需求驱动开发。

## Python 环境

默认使用标准 Python、pip 与 pyproject.toml。运行时不得依赖特定环境管理器。开发依赖通过 pip 25.1 及以上版本的 `--group dev` 安装。

## 架构回归检查

Python 子系统导入边界由 `tests/architecture/` 检查；API 回归使用 `python -m pytest apps/api/tests`。在 `apps/web` 执行 `npm run check:architecture` 检查静态模块依赖及循环，`npm run build` 同时执行该检查、类型检查和生产构建。官网分别构建 combined、home、docs 并检查部署链接；文档缺失简体中文译本或 Markdown 链接无法解析时构建失败。架构检查不能替代科学阶段验收，也不保证覆盖运行时动态依赖。
