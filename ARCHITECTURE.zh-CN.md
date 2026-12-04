# Ingot 架构设计

[English](ARCHITECTURE.md)

状态：首个本地科研纵向切片已实现并通过 CI；下文描述完整目标架构，其余能力尚待实现。八大核心子系统直接位于仓库根目录；不采用根级 src/ingot，不继承旧 Ingot。

## 使命

利用人工智能、科学计算、实验数据与领域知识自主探索、求解复杂科学问题并推动可验证的科学发现。科学优先，原生 AI，证据驱动。

## 模块职责

| 模块 | 职责 |
| --- | --- |
| `core` | 量纲、标识、引用及版本化能力协议；不拥有领域生命周期或基础设施。 |
| `data` | 拥有不可变数据版本、变量、观察、测量及质量记录。 |
| `compute` | 执行数值方法并返回产物、假设和不确定性；独立于大模型和数据库。 |
| `knowledge` | 拥有带来源的知识声明、文献、已知机制及证据索引；未经复核的假设不得成为知识。 |
| `intelligence` | 提供模型无关的推理与工具原语；无权决定科学有效性。 |
| `discovery` | 拥有假设、证据评估、发现、验证和候选方案；区分计算结果与科学声明。 |
| `scientist` | 拥有研究问题、目标、策略、决策、实验提案和反馈；在约束下选择行动。 |
| `runtime` | 拥有执行尝试、检查点、资源计量与隔离；不判断科学真伪。 |
| `domains` | 通过接口提供领域约束、语义和验证方法。 |
| `integrations` | 适配外部数据源与经核实的反馈；不自动控制设备。 |
| `infrastructure` | 实现存储、身份、授权和可观测性接口。 |
| `apps` | 组装实现并提供用户工作流；不重复科学规则。 |
| `tests` | 验证行为、边界及科学正确性。 |
| `benchmarks` | 版本化合成或公开数据、基线及评估协议。 |
| `examples` | 展示可复现的授权或合成科研案例。 |
| `deploy` | 仅提供经过测试的部署方案。 |
| `docs` | 维护双语设计、决策与实施状态。 |
| `scripts` | 可重复的开发操作。 |

## 目标目录

```text
Ingot/
├── assets/
│   ├── branding/
│   └── diagrams/
├── core/
│   ├── contracts/
│   ├── interfaces/
│   ├── registry/
│   ├── plugins/
│   └── events/
├── data/
│   ├── ingestion/
│   ├── datasets/
│   ├── metadata/
│   ├── quality/
│   ├── preprocessing/
│   ├── lineage/
│   └── versioning/
├── compute/
│   ├── mathematics/
│   ├── statistics/
│   ├── machine_learning/
│   ├── deep_learning/
│   ├── reinforcement_learning/
│   ├── scientific_ml/
│   ├── causal_inference/
│   ├── symbolic_regression/
│   ├── simulation/
│   ├── optimization/
│   ├── active_learning/
│   ├── signal_processing/
│   ├── uncertainty/
│   ├── explainability/
│   └── automl/
├── knowledge/
│   ├── literature/
│   ├── retrieval/
│   ├── graph/
│   ├── ontology/
│   ├── mechanisms/
│   ├── evidence/
│   └── review/
├── intelligence/
│   ├── models/
│   ├── agents/
│   ├── reasoning/
│   ├── planning/
│   ├── search/
│   ├── tools/
│   ├── memory/
│   └── multi_agent/
├── discovery/
│   ├── exploration/
│   ├── pattern/
│   ├── anomaly/
│   ├── hypothesis/
│   ├── causality/
│   ├── mechanism/
│   ├── falsification/
│   ├── validation/
│   ├── experiment_design/
│   └── solutions/
├── scientist/
│   ├── research/
│   ├── problem/
│   ├── strategy/
│   ├── planning/
│   ├── orchestration/
│   ├── investigation/
│   ├── decision/
│   ├── feedback/
│   ├── learning/
│   └── reporting/
├── runtime/
│   ├── execution/
│   ├── scheduler/
│   ├── workers/
│   ├── sandbox/
│   ├── resources/
│   ├── checkpoint/
│   └── distributed/
├── domains/
│   ├── industrial/
│   ├── biology/
│   ├── biomanufacturing/
│   ├── chemistry/
│   ├── materials/
│   └── physics/
├── integrations/
│   ├── files/
│   ├── databases/
│   ├── tdengine/
│   ├── instruments/
│   ├── lims/
│   └── eln/
├── infrastructure/
│   ├── persistence/
│   ├── storage/
│   ├── security/
│   └── observability/
├── website/             # Project website and documentation build
├── apps/
│   ├── web/
│   ├── api/
│   └── cli/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── scientific/
│   └── e2e/
├── benchmarks/
│   ├── datasets/
│   ├── baselines/
│   ├── evaluations/
│   └── replay/
├── examples/
│   ├── industrial/
│   ├── biology/
│   └── materials/
├── deploy/
│   ├── docker/
│   └── kubernetes/
├── docs/
│   ├── architecture/
│   ├── science/
│   ├── guides/
│   └── adr/
├── scripts/

├── .github/
├── README.md
├── README.zh-CN.md
├── ARCHITECTURE.md
├── ARCHITECTURE.zh-CN.md
└── AGENTS.md
```

子目录为能力地图；仅在有实际实现时创建。模块 README 主要说明边界；实际实现以源码和测试为准。

## 逻辑依赖

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture.zh-CN.dark.svg">
  <img src="assets/diagrams/architecture.zh-CN.svg" alt="Ingot 逻辑架构" width="100%">
</picture>

## 架构约束

箭头表示允许的逻辑调用而非强制导入。Core 不依赖其他子系统。Data、Compute、Knowledge、Intelligence、Runtime 平级；跨同级访问通过组合入口注入的窄接口。Scientist 拥有研究策略，Discovery 拥有科学评估，Runtime 拥有执行策略。领域和基础设施适配器向内依赖。禁止循环依赖，代码建立后用导入图测试强制检查。根目录是子系统边界而非必然的 Python 导入名；实现打包时选择带命名空间的发行包（如 ingot-compute / ingot_compute），避免发布 data、core 等通用顶层包。先采用单应用与本地工作节点，只有隔离、扩容或依赖需求得到证实时才拆分。

## 科学对象与归属

Core：标识、单位、约束、证据与产物引用。Data：数据集版本、变量、观察、测量。Compute：模型、预测、计算运行、不确定性。Knowledge：文献、知识声明、机制引用。Discovery：假设、证据评估、发现、验证、候选方案。Scientist：研究、问题、目标、决策、实验提案、实验反馈。Intelligence：模型请求、工具、计划。Runtime：任务、执行尝试、检查点、资源预算。跨边界使用稳定标识和不可变版本引用，不将所有模型集中在 Core。原始证据产物保留溯源；Discovery 负责评估，Knowledge 负责复核后的声明和索引。

## 科研闭环

定义问题及可衡量成功标准 → 冻结数据与知识快照 → 探索 → 生成竞争性可证伪假设 → 检验与寻找反证 → 评估候选方案 → 设计有区分力的实验 → 人工审批 → 核实实验反馈 → 更新发现和决策。允许分支、并行、重试、证据不足及终止。预算、安全边界、证据充分或无可行下一步时停止。研究结果可以是有支持的解决方案、被否定的假设或明确的证据缺口；解决问题不要求必须发现新知识。

## 扩展契约

能力清单声明稳定 ID、版本、输入输出模式、科学假设、支持模态、资源需求、权限和复现要求。注册中心解析兼容能力；选择依据适用性、证据质量、成本与约束，而非仅模型偏好。插件实现类型化接口并通过契约和科学测试。拒绝不兼容版本及未授权能力。运行清单固定插件与环境版本。仅加载可信插件；不可信执行采用进程外隔离，限制网络、文件系统与预算。事件带版本、ID 和幂等键；持久化检查点及执行尝试；重试不得重复外部副作用。不提前建设通用插件加载器或分布式总线。

## 科学严谨性

每次计算记录数据哈希与版本、方法及实现版本、参数、适用时的随机种子、环境、排除记录、假设、不确定性和产物引用。区分观察、相关性、假设、因果声明与已验证发现。考虑缺失、批次效应、混杂、泄漏、多重比较及样本依赖。按需使用独立留出集或前瞻实验，不反复利用验证集调参。因果声明须有明确识别假设与证据；机制声明须有区分性检验。大模型输出是提案而非证据。保留阴性结果和矛盾证据，记录验证范围与限制，允许无法得出结论。

## 安全与运行

按研究范围授权数据和工具访问；多用户部署前强制租户隔离。机密数据和密钥不得进入 Git 或日志。检索内容及模型生成代码均视为不可信。实施资源配额、取消、审计、产物完整性及恢复机制。重大实验与外部操作须人工审批；不自主控制设备。实验提案和真实测量是独立记录，反馈须核实。

## 技术与范围

Python 为初始科学计算语言；React/TypeScript、FastAPI 为应用候选。NumPy/SciPy、Polars/Arrow、scikit-learn、PyTorch、PyMC、BoTorch、DoWhy/EconML、PySR 为按需候选。PostgreSQL、S3 兼容存储、pgvector、持久任务引擎及 MLflow 按需评估。多个包确有需要时采用 uv workspace。先 Docker Compose 后集群编排。引入依赖前验证许可证、兼容性及性能。不替代工业数据库、MES、SCADA、LIMS，不训练基础大模型，不建设通用智能体平台。工业研发是首个领域，优化仅为一种科学能力。

## 评估与交付

首个纵向切片：授权或合成表格实验、质量报告、可复现基线分析、候选相关性、独立检验、证据报告及下一步建议。与简单统计基线及专家复核比较。衡量误发现、复现性、校准、按预定义标准的求解成功率、实验成本与时间；报告分母及不确定性。独立验证前不得宣称工业就绪或研发突破。高级机器学习、强化学习、多模态及自动化实验室集成须由具体问题驱动。
