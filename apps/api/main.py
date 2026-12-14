from pathlib import Path

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException
from apps.api.schemas.errors import ApiError, STATUS_CODES
from fastapi.staticfiles import StaticFiles
from apps.api.routers import molding, projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs

app = FastAPI(title="Ingot Research API", version="0.1")
for resource in (molding, projects, datasets, analysis, reports, experiments, tasks, knowledge, assistant, jobs):
    app.include_router(resource.router)

@app.exception_handler(HTTPException)
async def handle_http_error(request, error):
    if not request.url.path.startswith("/api/"):
        return await http_exception_handler(request, error)
    code = error.code if isinstance(error, ApiError) else STATUS_CODES.get(error.status_code, "request_failed")
    body = {"code": code, "detail": error.detail}
    if isinstance(error, ApiError) and error.context:
        body["context"] = error.context
    return JSONResponse(body, status_code=error.status_code, headers=error.headers)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request, error):
    if not request.url.path.startswith("/api/"):
        return await request_validation_exception_handler(request, error)
    return JSONResponse({"code": "invalid_request", "detail": jsonable_encoder(error.errors())}, status_code=422)


workbench_dist = Path(__file__).resolve().parents[1] / "web" / "dist"
workbench_index = workbench_dist / "index.html"

if workbench_index.is_file():
    def workbench_page():
        return FileResponse(workbench_index, headers={"Cache-Control": "no-cache"})

    for path in ("/", "/overview", "/projects", "/datasets", "/analysis", "/knowledge", "/discovery",
                 "/research-tasks", "/experiments", "/runs", "/settings", "/reports"):
        app.add_api_route(path, workbench_page, methods=["GET", "HEAD"], include_in_schema=False)
    app.mount("/assets", StaticFiles(directory=workbench_dist / "assets"), name="workbench-assets")
