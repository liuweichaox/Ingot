"""Build a local example from the repository's public industrial fixtures."""
import json
from pathlib import Path

from apps.api.schemas.research import DatasetRequest
from apps.api.services.computation import analyze_pair, profile
from apps.api.services.tables import dataset_body, read_table

FIXTURES = Path(__file__).resolve().parents[3] / "examples" / "industrial"


def example_evidence():
    schema = json.loads((FIXTURES / "schema.json").read_text(encoding="utf-8"))
    datasets, tables, reports = [], [], []
    for name, filename in (("Training", "multivariate.csv"),
                           ("Validation", "multivariate_validation.csv")):
        request = DatasetRequest(
            name=name, source_kind="synthetic", observation_id=schema["observation_id"],
            variables=schema["variables"], csv_text=(FIXTURES / filename).read_bytes().decode("utf-8"),
        )
        table = read_table(request.model_dump())
        dataset = dataset_body(request, table)
        tables.append(table)
        datasets.append(dataset)
        reports.append({
            "method": "profile", "source_kind": "synthetic",
            "dataset_ids": [dataset["id"]], "report": profile(table),
        })

    features = ["temperature_c", "pressure_kpa"]
    for method in ("hypotheses", "multivariate"):
        result = analyze_pair(*tables, method, features, 0.3, "synthetic")
        reports.append({**result, "dataset_ids": [dataset["id"] for dataset in datasets]})
    return datasets, reports
