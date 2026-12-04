# Synthetic industrial baseline / 合成工业基线

Both CSVs are deterministic, artificial temperature/response pairs. They are not real experimental observations, and do not establish physical relationships or statistical independence. They demonstrate the local CLI and report format only.

两份 CSV 均为确定性构造的温度与响应示例，不是真实实验数据，不证明物理关系或统计独立性。仅用于演示本地 CLI 与证据报告格式。

```bash
python -m pip install .
ingot --explore examples/industrial/explore.csv --validate examples/industrial/validation.csv --x temperature_c --y response_index --question "Positive synthetic association" --direction positive --minimum-effect 0.5 --output report.json
python -m unittest discover -s tests -v
```

Use a new output filename on each run. The report retains dataset SHA-256, excluded row counts, method version, sample size, estimated Pearson correlation, approximate Fisher confidence interval and negative/inconclusive evidence. This is a single prespecified association baseline, not an autonomous research system.
