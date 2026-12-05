# 合成工业基线

两份 CSV 为确定性构造的温度与响应数据，用于演示本地 CLI 和证据报告格式。

```bash
python -m pip install .
ingot --explore examples/industrial/explore.csv --validate examples/industrial/validation.csv --x temperature_c --y response_index --question "Positive synthetic association" --direction positive --minimum-effect 0.5 --output report.json
python -m unittest discover -s tests -v
```

每次运行使用新的输出文件名。报告记录数据摘要、排除行数、方法版本、样本量、Pearson 相关系数、近似 Fisher 置信区间及反证或不确定结果。合成数据不构成真实工业验证。
