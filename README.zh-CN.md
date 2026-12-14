<a id="ingot-home"></a>
<div align="center">
  <a href="https://github.com/liuweichaox/Ingot">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/branding/ingot-mark-dark.svg">
      <img src="assets/branding/ingot-mark.svg" alt="Ingot" width="128" height="128">
    </picture>
  </a>
  <h1>Ingot</h1>
  <p><strong>非球面玻璃镜片模压与科研平台</strong></p>
  <p>从图纸公差到模压与检测追溯</p>
  <p><a href="https://liuweichaox.github.io/Ingot/zh-CN/">官网</a> · <a href="https://liuweichaox.github.io/Ingot/docs/zh-CN/">文档站</a> · <a href="README.md">English</a> · <a href="ARCHITECTURE.zh-CN.md">架构文档</a> · <a href="docs/roadmap.zh-CN.md">研发路线</a> · <a href="https://github.com/liuweichaox/Ingot/issues">问题与建议</a></p>
  <p>
    <a href="LICENSE"><img alt="Apache-2.0 license" src="https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/liuweichaox/Ingot?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/forks"><img alt="GitHub forks" src="https://img.shields.io/github/forks/liuweichaox/Ingot?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/issues"><img alt="GitHub issues" src="https://img.shields.io/github/issues/liuweichaox/Ingot?style=flat-square"></a>
    <a href="docs/roadmap.zh-CN.md"><img alt="Development stage: implementation" src="https://img.shields.io/badge/stage-implementation-3578A8?style=flat-square"></a>
  </p>
  <p><strong>科学优先 · AI 原生 · 证据驱动</strong></p>
</div>

> [!NOTE]
> 当前八大核心子系统均已有初始实现：数据质量、统计与回归、竞争性假设、条件因果估计、受约束方案搜索、检查点运行时、模型提案及知识复核。尚无正式发布或真实工业实验验收。

<details>
<summary>目录</summary>
<ul>
  <li><a href="#项目概览">项目概览</a></li>
  <li><a href="#科研能力">科研能力</a></li>
  <li><a href="#系统架构">系统架构</a></li>
  <li><a href="#科研工作流">科研工作流</a></li>
  <li><a href="#技术路线">技术路线</a></li>
  <li><a href="#开始使用">开始使用</a></li>
  <li><a href="#研发路线图">研发路线图</a></li>
  <li><a href="#参与贡献">参与贡献</a></li>
  <li><a href="#许可证与联系">许可证与联系</a></li>
</ul>
</details>

## 项目概览

Ingot 专注于透明非球面玻璃镜片的非等温模压。玻璃在模具内加热后压制。产品图纸和公差定义目标，每次模压关联材料、模具、设备、整套工艺参数、样品和实测结果。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 科研能力

| 目标能力 | 研究价值 |
| --- | --- |
| 科学数据分析 | 识别数据质量问题、异常与候选规律 |
| 科学计算 | 按适用条件选择统计、机器学习、仿真与优化方法 |
| 科学推理 | 结合知识与证据形成可检验的竞争性假设 |
| 自主问题求解 | 在目标、成本与安全约束下评估候选方案 |
| 科学发现 | 寻找反证、检验因果与机制假设 |
| 实验闭环 | 设计区分性实验，并依据经核实的反馈更新判断 |



<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 系统架构

八大核心子系统直接位于仓库根目录，按稳定科研职责划分，不按特定 AI 框架划分。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture.zh-CN.dark.svg">
  <img src="assets/diagrams/architecture.zh-CN.svg" alt="Ingot 逻辑架构" width="100%">
</picture>

| 核心模块 | 职责 |
| --- | --- |
| [`core/`](core/README.zh-CN.md) | 共享科学契约与能力接口 |
| [`data/`](data/README.zh-CN.md) | 实验数据集、质量与溯源 |
| [`compute/`](compute/README.zh-CN.md) | 数学、统计、机器学习、深度学习、强化学习、因果推断与优化 |
| [`knowledge/`](knowledge/README.zh-CN.md) | 文献、经复核的知识声明与证据 |
| [`intelligence/`](intelligence/README.zh-CN.md) | 模型无关的推理、智能体与工具 |
| [`discovery/`](discovery/README.zh-CN.md) | 假设、证伪、验证与解决方案 |
| [`scientist/`](scientist/README.zh-CN.md) | 研究策略、问题求解与反馈 |
| [`runtime/`](runtime/README.zh-CN.md) | 执行、隔离、调度与资源管理 |

领域扩展、外部适配、基础设施和应用入口分别位于 [domains/](domains/README.zh-CN.md), [integrations/](integrations/README.zh-CN.md), [infrastructure/](infrastructure/README.zh-CN.md), [apps/](apps/README.zh-CN.md)。

扩展依赖版本化科学契约、能力注册、插件接口与独立验证。计算不依赖大模型或数据库；运行时不判断科学真伪。

**[完整架构与目录设计](ARCHITECTURE.zh-CN.md)**

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 科研工作流

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/workflow.zh-CN.dark.svg">
  <img src="assets/diagrams/workflow.zh-CN.svg" alt="Ingot 科研闭环" width="100%">
</picture>

每次研究应记录数据版本、方法、参数、假设、不确定性与证据来源。相关性不等于因果，大模型输出不等于科学证据。允许否定假设、证据不足与终止研究；不承诺必然发现新知识，也不自主控制设备。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 技术路线

以下为架构文档中的候选技术，并非已经安装或集成的依赖。

| 方向 | 候选技术 |
| --- | --- |
| 科学计算 | Python, NumPy, SciPy, Polars, Arrow |
| 机器学习与不确定性 | scikit-learn, PyTorch, PyMC |
| 实验优化与因果 | BoTorch, DoWhy, EconML, PySR |
| 应用层 | FastAPI, React, TypeScript |
| 存储与部署 | PostgreSQL, S3-compatible storage, Docker Compose |

依赖按科研需求逐步引入，并评估许可证、兼容性及性能；不提前部署复杂基础设施。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 开始使用

工作台首页是模压台账。选择“登记模压”，填写图纸版本、中心厚度与对称公差、两面 PV 上限和设备信息。整套配方每行填写一个“参数名=值 单位”。配方编号须包含版本。可附 UTF-8 CSV，首列 time_s 为非负、严格递增的秒数，其余列为数值信号，列名请注明单位。文件最多 500 万字符。保存后从模压曲线选择通道查看并缩放时间序列。

完成的循环可按模穴登记样品，中断的循环保留记录。按样品逐次登记仪器、方法与测量值。中心厚度用 mm，两面 PV 用 μm。超限标记超差，同项复测结论不一致时提示复核。三项均在闭区间内仅表示初筛达标。需人工确认口径、基准、仪器可比性及其他验收条件。记录只追加，编号唯一，导出 JSON 包含全部原始曲线。科研概览位于 /overview，台账尚未自动转入建模数据集。仅供本地单用户使用。

Web 科研工作台是统一用户入口。通过 [工作台启动说明](apps/web/README.zh-CN.md) 开展研究；Python API 面向程序化科研与集成。

工作台启动后，可直接[创建合成示例](apps/web/README.zh-CN.md#运行合成示例)，查看两组数据的质量报告、假设检验和模型比较，并从原始 CSV 复核四份报告。

需要 Git 和 Python 3.11 或以上版本，推荐 3.12。使用标准 Python 与 pip。首个本地科研案例无需外部服务。

```bash
git clone https://github.com/liuweichaox/Ingot.git
cd Ingot
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m benchmarks.synthetic
```

最后一条命令运行 100 次合成试验并输出 JSON。查看 `body.result.gates` 中的五项检查和 `body.result.limitations` 中的适用限制。参见[复现说明与反馈入口](docs/benchmark.zh-CN.md)或[工作台示例数据](examples/industrial/README.zh-CN.md)。

如需运行科研引擎测试，请在同一虚拟环境执行：

```bash
python -m pip install --upgrade pip
python -m pip install --group dev
python -m pytest
```

建议首先阅读 [架构](ARCHITECTURE.zh-CN.md), [文档索引](docs/README.zh-CN.md) 与 [工程规范](docs/engineering.zh-CN.md)。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 研发路线图

| 阶段 | 计划交付 |
| --- | --- |
| V0.1 | 可信数据与可复现基线分析 |
| V0.2 | 假设检验、证伪与方案评估 |
| V0.3 | 有预算约束的自主研究与可恢复执行 |
| V0.4 | 实验设计、审批与经核实的反馈 |
| V0.5 | 真实工业试点与独立验证 |
| V1.0 | 独立科学评估、安全与部署验收 |

V0.1、V0.2 的初始切片及 V0.3 的运行时、模型提案、知识引擎已通过测试；完整科研验收仍待完成。详见 [完整研发路线图](docs/roadmap.zh-CN.md)。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 参与贡献

欢迎围绕科学方法、可复现计算、领域知识、验证方法及软件架构提出建议。贡献应遵循 [工程规范](docs/engineering.zh-CN.md)，保持双语文档一致，区分规划与实际实现。

建议先在 [Issues](https://github.com/liuweichaox/Ingot/issues) 中讨论重大变更，再从自己的 fork 创建分支并提交 [Pull Request](https://github.com/liuweichaox/Ingot/pulls)。 请附验证方法、数据来源和已知限制；不要提交机密实验数据或密钥。

<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>

---

## 许可证与联系

Ingot 原创代码及文档采用 [Apache License 2.0](LICENSE)，另有声明的内容除外。第三方材料保留原许可证，参见[第三方授权核查](THIRD_PARTY_LICENSES.md)及 [NOTICE](NOTICE)。另见[贡献指南](CONTRIBUTING.md)、[社区行为准则](CODE_OF_CONDUCT.md)、[安全政策](SECURITY.md)及[引用信息](CITATION.cff)。

项目讨论与联系渠道: [GitHub Issues](https://github.com/liuweichaox/Ingot/issues) · [GitHub](https://github.com/liuweichaox/Ingot).


<p align="right"><a href="#ingot-home">返回顶部 ↑</a></p>
