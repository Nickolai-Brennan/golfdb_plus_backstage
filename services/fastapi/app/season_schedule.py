"""Read-only, authenticated seasonal PGA TOUR tournament schedule endpoints.

These endpoints deliberately do not use the draft ingestion scheduler.
The source dates are tournament-week boundaries, not guaranteed competition dates.
"""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict

from .data_ops import authorize, query

router = APIRouter(
    prefix="/api/v1",
    tags=["Tournament Schedule"],
    dependencies=[Depends(authorize)],
)

class TournamentScheduleRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schedule_id: str
    season: int
    event_name: str
    week_start: date
    week_end: date
    course_name: str | None
    location_name: str | None
    fedexcup_points: int | None
    event_category: str
    pga_event_id: str | None
    identity_status: str
    date_basis: str
    source_url: str
    source_published: date
    notes: str | None

@router.get("/schedule", response_model=list[TournamentScheduleRow])
def get_schedule(
    season: Annotated[int, Query(ge=2000, le=2100)] = 2027,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0, le=100000)] = 0,
) -> list[dict]:
    """Paginated public-domain event metadata, behind existing service authentication."""
    return query(
        """SELECT schedule_id,season,event_name,week_start,week_end,
                  course_name,location_name,fedexcup_points,event_category,
                  pga_event_id,identity_status,date_basis,source_url,
                  source_published,notes
           FROM reference.season_schedule
           WHERE season=%s AND tour_code='PGA'
           ORDER BY week_start,schedule_id LIMIT %s OFFSET %s""",
        (season, limit, offset),
    )
