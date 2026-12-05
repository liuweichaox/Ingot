# Engineering rules / 工程规范

- Read ARCHITECTURE.md and ARCHITECTURE.zh-CN.md; keep both languages aligned. / 阅读双语架构并保持同步。
- Preserve root subsystem boundaries and inward dependencies; no root src/ingot. / 保持根级子系统及向内依赖，不恢复根级 src/ingot。
- Implement tested vertical slices, not empty capability scaffolding or invented results. / 实现有测试的纵向切片，不堆砌空能力或虚构结果。
- Keep compute independent of LLMs and databases; enforce contracts and scientific tests. / 科学计算独立于大模型与数据库，强制契约及科学测试。
- Preserve provenance, uncertainty, negative evidence and limitations; association is not causation. / 保留溯源、不确定性、反证和限制；相关不等于因果。
- Human approval for consequential experiments; no automatic device control. / 重大实验人工审批，不自动控制设备。
- Never commit secrets or confidential data. / 不提交密钥或机密数据。
- Report actual verification and distinguish planned from implemented capabilities. / 报告实际验证，区分规划与实现。

- Industrial R&D is the sole product scope; prioritize original stage acceptance and concrete industrial research needs. / 工业研发是唯一产品范围，优先完成原定阶段验收，以实际工业科研需求驱动开发。
