# tests — 软件与科学测试

[English](README.en.md) · [总体架构](../ARCHITECTURE.md)

使用 pytest 验证科研引擎的数值行为、科学契约、子系统依赖和工业研究闭环。测试文件采用 `test_*.py` 命名，按实际测试职责组织；应用接口测试位于 `apps/api/test_api.py`。

在仓库根目录运行 `python -m pytest -q` 执行引擎测试。合成评估位于 `benchmarks/`，可复现案例位于 `examples/`。自动化测试通过不等同于真实工业验收。
