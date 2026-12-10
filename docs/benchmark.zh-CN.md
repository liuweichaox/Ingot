# 科研能力基准 / V0.3-G

[English](benchmark.md)

在仓库根目录执行 `python -m pip install -e .` 后运行：

```bash
python -m pytest tests/benchmarks -q
python -c "import json; from benchmarks.synthetic import benchmark; print(json.dumps(benchmark(20261204, 100)))"
```

第一条命令验证可复现性与安全门禁，第二条输出同一个已验证产物。项目不提供命令行入口。

公开合成基准：独立高斯模拟数据、每组 160 个观测，默认 100 次重复。固定随机种子；每次重复分别评估零相关下正向假设重复支持率、真实正相关重复支持率、相反相关方向冲突识别率、已知线性因果效应的区间覆盖率和绝对误差。

强制门禁：潜在未观测混杂拒绝、样本不足拒绝、奇异设计拒绝、有限网格最优解恢复及预算约束。蒙特卡洛估计有抽样不确定性，不作为固定通过率门禁，也不是一般意义的 FDR。

基准是公开的合成算法测试，不能替代盲测、真实科研验证、大模型推理评价或资源隔离测试。
