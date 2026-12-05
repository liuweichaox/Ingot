from fastapi import FastAPI
from apps.api.routers import projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs

app = FastAPI(title="Ingot Research API", version="0.1")
for resource in (projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs):
    app.include_router(resource.router)
