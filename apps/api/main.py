from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from apps.api.routers import projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs

app = FastAPI(title="Ingot Research API", version="0.1")
for resource in (projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs):
    app.include_router(resource.router)

workbench_dist = Path(__file__).resolve().parents[1] / "web" / "dist"
workbench_index = workbench_dist / "index.html"

if workbench_index.is_file():
    def workbench_page():
        return FileResponse(workbench_index, headers={"Cache-Control": "no-cache"})

    for path in ("/", "/projects", "/datasets", "/analysis", "/knowledge", "/discovery",
                 "/research-tasks", "/experiments", "/runs", "/settings", "/reports"):
        app.add_api_route(path, workbench_page, methods=["GET", "HEAD"], include_in_schema=False)
    app.mount("/assets", StaticFiles(directory=workbench_dist / "assets"), name="workbench-assets")
