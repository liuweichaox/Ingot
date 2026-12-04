"""Compose schema-bound exploratory reports through injected compute ports."""
from dataclasses import asdict
import platform

def profile_table(table, summarize, associations):
    names = [v.name for v in table.schema.variables]
    summaries = {name:asdict(summarize(row[i] for row in table.rows if row[i] is not None))
                 for i,name in enumerate(names)}
    return {
        "report_schema":"profile/1",
        "dataset":asdict(table.ref),
        "snapshot_id":table.snapshot_id,
        "schema_sha256":table.schema.digest,
        "schema":asdict(table.schema),
        "environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
        "method":"descriptive-pairwise-pearson/1",
        "row_count":len(table.rows),
        "quality":table.profile(),
        "issues":[asdict(issue) for issue in table.issues],
        "summaries":summaries,
        "associations":associations(table.rows,names),
        "limitations":["Exploratory only; no confirmatory hypothesis assessment",
                       "Pairwise complete cases may differ in sample size and population",
                       "Unit labels are metadata, not automatic unit conversion",
                       "Range violations are excluded, not corrected",
                       "Observation IDs are unique within this snapshot; independence is not established"]
    }
