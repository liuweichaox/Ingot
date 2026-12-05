"""Bounded, resumable research workflows using the trusted runtime registry."""
from pathlib import Path
from tempfile import TemporaryDirectory
from pydantic import BaseModel, Field
from ingot_core.artifacts import Capability, envelope, digest
from ingot_core.registry import Registry
from ingot_runtime.execution import Runner, Task, Plan
from ingot_data.table import load_table
from apps.api.services.experiments import schema_for
from apps.api.services import computation as services
from ingot_scientist.policy import decide
from ingot_core.artifacts import verify

PROFILE = Capability("ingot.workbench.profile", "1", "dataset/1", "profile/1", ())
DECISION = Capability("ingot.workbench.research_decision", "1", "discovery/1", "decision/1", ())
DISCOVER = Capability("ingot.workbench.discovery", "1", "paired-datasets/1", "discovery/1", ())

class ResearchTask(BaseModel):
    training_id: str
    validation_id: str
    features: list[str] = Field(min_length=1, max_length=29)
    threshold: float = Field(gt=0, lt=1, default=0.3)
    max_attempts: int = Field(ge=4, le=10, default=5)

def workflow(project_id, request, train, validation, db_path):
    schema = schema_for(train)
    if schema.digest != schema_for(validation).digest or train["source_kind"] != validation["source_kind"]:
        raise ValueError("Dataset schemas and source classifications must match")
    allowed = {v.name for v in schema.variables if v.role == "feature"}
    if len(set(request.features)) != len(request.features) or not set(request.features) <= allowed:
        raise ValueError("Select distinct schema features")
    with TemporaryDirectory() as folder:
        tables = []
        for i, dataset in enumerate((train, validation)):
            path = Path(folder) / f"{i}.csv"
            path.write_bytes(dataset["csv_text"].encode("utf-8"))
            tables.append(load_table(path, schema))
        a, b = tables
        if a.ref.sha256 == b.ref.sha256 or set(a.ids) & set(b.ids):
            raise ValueError("Training and validation observations must not overlap")
        registry = Registry()
        def profile(inputs, dependencies):
            table = a if inputs["training_id"] == train["id"] else b
            return envelope(PROFILE, inputs, {}, services.profile(table), {})
        def validation_profile(inputs, dependencies):
            return envelope(VALIDATION, inputs, {}, services.profile(b), {})
        def discover(inputs, dependencies):
            return envelope(DISCOVER, inputs, {"profiles": {k:v["sha256"] for k,v in dependencies.items()}},
                            services.hypotheses(a, b, tuple(inputs["features"]), inputs["threshold"]), {})
        def decision(inputs, dependencies):
            discovery = dependencies['discovery']
            if not verify(discovery):
                raise ValueError('Invalid discovery checkpoint')
            evidence = discovery['body']['result']
            result = decide(evidence, inputs['features'])
            return envelope(DECISION, {'discovery': discovery['sha256'], 'evidence': evidence['sha256']}, {}, result, {})
        registry.register(DECISION, decision)
        registry.register(PROFILE, profile)
        registry.register(VALIDATION, validation_profile)
        registry.register(DISCOVER, discover)
        registry.seal()
        def task(name, cap, dependencies=()):
            return Task(name, cap.identifier, cap.version, cap.input_schema, cap.output_schema, dependencies)
        plan = Plan((task("training_profile", PROFILE), task("validation_profile", VALIDATION),
                     task("discovery", DISCOVER, ("training_profile", "validation_profile")),
                     task("decision", DECISION, ("discovery",))), request.max_attempts)
        inputs = {"project_id": project_id, **request.model_dump()}
        runner = Runner(db_path, registry)
        try:
            return runner.run(plan, inputs)
        finally:
            runner.close()

VALIDATION = Capability("ingot.workbench.validation_profile", "1", "dataset/1", "profile/1", ())
