"""Compose existing factorial design and manual feedback capabilities."""
from typing import Literal
from pydantic import BaseModel, Field, FiniteFloat
from ingot_compute.design import design, CAPABILITY
from ingot_data.table import Schema, Variable
from ingot_scientist.experiments import propose_design
from ingot_scientist.feedback import review, collect

class DesignRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1, max_length=2000)
    protocol: str = Field(min_length=1, max_length=2000)
    levels: dict[str, tuple[FiniteFloat, FiniteFloat]]
    replicates: int = Field(ge=2, le=20)
    seed: int = Field(ge=0, lt=2**32)
    cost_per_run: FiniteFloat = Field(ge=0)
    budget: FiniteFloat = Field(ge=0)

class ReviewRequest(BaseModel):
    reviewer: str = Field(min_length=1, max_length=2000)
    decision: Literal["accepted_for_manual_reviewed_work", "rejected"]
    rationale: str = Field(min_length=1, max_length=2000)

class Measurement(BaseModel):
    run_id: str
    point: dict[str, FiniteFloat]
    status: Literal["completed", "failed"]
    response: FiniteFloat | None
    actual_cost: FiniteFloat = Field(ge=0)
    note: str = Field(min_length=1, max_length=2000)

class FeedbackRequest(BaseModel):
    review_id: str
    reviewer: str = Field(min_length=1, max_length=2000)
    source: str = Field(min_length=1, max_length=2000)
    source_kind: Literal["synthetic", "measured_attestation"]
    measurements: list[Measurement] = Field(min_length=1, max_length=5120)

def schema_for(dataset):
    return Schema(dataset["observation_id"], tuple(Variable(**v) for v in dataset["variables"]))

def design_artifact(dataset, request):
    schema = schema_for(dataset)
    factors = [v.name for v in schema.variables if v.role == "feature"]
    if set(factors) != set(request.levels):
        raise ValueError("Specify two levels for every schema feature")
    spec = request.model_dump(exclude={"dataset_id"})
    spec["factors"] = factors
    return propose_design(schema, spec, design, CAPABILITY)

def review_artifact(proposal, request):
    return review(proposal, request.reviewer, request.decision, request.rationale)

def feedback_artifact(dataset, proposal, approval, request):
    return collect(proposal, approval, [m.model_dump() for m in request.measurements],
                   schema_for(dataset), request.reviewer, request.source, request.source_kind)


class Candidate(BaseModel):
    point: dict[str, FiniteFloat]
    cost: FiniteFloat = Field(gt=0)

class ActiveRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1, max_length=2000)
    protocol: str = Field(min_length=1, max_length=2000)
    candidates: list[Candidate] = Field(min_length=1, max_length=10000)
    budget: FiniteFloat = Field(ge=0)
    max_runs: int = Field(ge=1, le=100)

def active_artifact(dataset, request):
    import numpy as np
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from ingot_data.table import load_table
    from ingot_compute.active import select, CAPABILITY as ACTIVE
    from ingot_scientist.active import propose
    schema = schema_for(dataset)
    spec = request.model_dump(exclude={"dataset_id"})
    spec["features"] = [v.name for v in schema.variables if v.role == "feature"]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "input.csv"
        path.write_bytes(dataset["csv_text"].encode("utf-8"))
        table = load_table(path, schema)
        return propose(table, spec, select, ACTIVE, {"numpy": np.__version__})


class BayesianRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1,max_length=2000)
    protocol: str = Field(min_length=1,max_length=2000)
    candidates: list[Candidate] = Field(min_length=1,max_length=10000)
    budget: FiniteFloat = Field(ge=0)
    direction: Literal["maximize","minimize"] = "maximize"
    acquisition: Literal["ei","ucb"] = "ei"
    length_scale: FiniteFloat = Field(default=1,ge=.05,le=10)
    noise: FiniteFloat = Field(default=.05,ge=.0001,le=2)
    beta: FiniteFloat = Field(default=2,ge=0,le=20)
    xi: FiniteFloat = Field(default=0,ge=0,le=2)

def bayesian_artifact(dataset,request):
    import numpy as np
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from ingot_data.table import load_table
    from ingot_compute.bayesian import recommend,CAPABILITY
    from ingot_scientist.bayesian import propose
    schema=schema_for(dataset)
    spec=request.model_dump(exclude={"dataset_id"})
    spec["features"]=[v.name for v in schema.variables if v.role=="feature"]
    with TemporaryDirectory() as folder:
        path=Path(folder)/"input.csv"
        path.write_bytes(dataset["csv_text"].encode("utf-8"))
        return propose(load_table(path,schema),spec,recommend,CAPABILITY,{"numpy":np.__version__})
