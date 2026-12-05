# Synthetic industrial baseline

Both CSVs are deterministic, artificial temperature/response pairs. They are not real experimental observations, and do not establish physical relationships or statistical independence. They demonstrate the local CLI and report format only.


```bash
python -m pip install .
ingot --explore examples/industrial/explore.csv --validate examples/industrial/validation.csv --x temperature_c --y response_index --question "Positive synthetic association" --direction positive --minimum-effect 0.5 --output report.json
python -m unittest discover -s tests -v
```

Use a new output filename on each run. The report retains dataset SHA-256, excluded row counts, method version, sample size, estimated Pearson correlation, approximate Fisher confidence interval and negative/inconclusive evidence. This is a single prespecified association baseline, not an autonomous research system.
