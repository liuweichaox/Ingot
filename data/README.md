# data — Scientific data

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Own immutable dataset versions, variables, observations, measurements and quality records.

Implemented: strict schema-bound CSV parsing with explicit units, exactly one response variable and a declared observation identifier, immutable numeric table snapshots with `missing`, `invalid_numeric` and `out_of_range` issues, and append-only training snapshots that add accepted feedback as a new CSV version.

Missing and duplicate observation identifiers are rejected rather than repaired, and values are never imputed. Preprocessing, deduplication across sources, temporal data and database storage remain design goals.
