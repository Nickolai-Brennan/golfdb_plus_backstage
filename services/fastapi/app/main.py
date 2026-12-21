"""Minimal standalone FastAPI service for the Backstage integration."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="GolfDB+ Developer API",
    version="0.1.0",
    description="Starter service for catalog integration. No golf data or database access yet.",
    servers=[{"url": "http://localhost:8000", "description": "Local development only"}],
)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["golfdb-developer-api"]


@app.get("/health", response_model=HealthResponse, tags=["Operations"])
def health() -> HealthResponse:
    """Check API process liveness; this does not verify database connectivity."""
    return HealthResponse(status="ok", service="golfdb-developer-api")
