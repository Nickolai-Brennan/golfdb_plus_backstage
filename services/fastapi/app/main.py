"""Standalone GolfDB+ Developer API."""
from typing import Literal

from fastapi import FastAPI, Request
from pydantic import BaseModel
from .data_ops import router
from .research_archive import router as research_router

app = FastAPI(
    title="GolfDB+ Developer API",
    version="0.2.0",
    description="Authenticated read-only operations metadata, mapping review and draft schedules. No ingestion writes.",
    servers=[
        {"url": "https://golfdb-plus-fastapi-7vak.onrender.com", "description": "Protected production API"},
        {"url": "http://localhost:8000", "description": "Local development"},
    ],
)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["golfdb-developer-api"]


@app.get("/health", response_model=HealthResponse, tags=["Operations"])
def health() -> HealthResponse:
    """Process liveness only; use authenticated readiness to check Neon."""
    return HealthResponse(status="ok", service="golfdb-developer-api")


@app.middleware("http")
async def prevent_metadata_caching(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/v1/data-ops/", "/api/v1/archive", "/api/v1/catalog/stack")):
        response.headers["Cache-Control"] = "private, no-store"
    return response


app.include_router(router)
app.include_router(research_router)
