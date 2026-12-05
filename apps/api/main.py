from fastapi import FastAPI
from apps.api.routers.workbench import router

app = FastAPI(title="Ingot Research API", version="0.1")
app.include_router(router)
