"""Authenticated read-only GolfDB+ Data Operations API.

No mutation endpoints, dynamic SQL, raw payloads, or source credentials.
"""
from datetime import datetime
import hmac
import json
import logging
import os
import ssl
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, Depends, HTTPException, Query, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, ValidationError

logger = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False, description="Server-side Data Operations token. Never put it in a browser bundle.")
UNAUTHORIZED = {401: {"description": "Missing or invalid service credential"},
                503: {"description": "Data Operations configuration or database unavailable"}}
SCHEMAS = ["data_quality", "event_tracking", "hole_tracking", "ingestion", "lineage",
           "model_registry", "range_tracking", "reconciliation", "reference", "round_tracking",
           "serving", "shot_tracking", "statistics", "strokes_gained"]


def authorize(credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]) -> None:
    token = os.environ.get("DATA_OPS_API_TOKEN", "")
    if len(token) < 32:
        # Fail closed before any database access, including when deploy is incomplete.
        raise HTTPException(status_code=503, detail="Data Operations is not configured")
    if credentials is None or not hmac.compare_digest(credentials.credentials.encode(), token.encode()):
        raise HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Bearer"})


router = APIRouter(prefix="/api/v1/data-ops", tags=["Data Operations"], dependencies=[Depends(authorize)],
                   responses=UNAUTHORIZED)
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=100000)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Column(Record):
    name: str
    type: str
    nullable: bool


class Constraint(Record):
    type: Literal["p", "f", "u", "c", "x"]
    name: str
    definition: str


class Table(Record):
    name: str
    schema_name: str
    estimated_rows: int | None
    columns: list[Column]
    constraints: list[Constraint]


class SchemaMap(Record):
    database: Literal["golfdb_plus"] = "golfdb_plus"
    row_count_type: Literal["estimate"] = "estimate"
    tables: list[Table]


class Source(Record):
    source_key: str
    source_kind: str
    enabled: bool


class Dataset(Record):
    dataset_key: str
    source_key: str
    entity_type: str
    grain: str
    enabled: bool


class Run(Record):
    run_id: UUID
    source_key: str
    status: str
    started_at: datetime
    finished_at: datetime | None


class QualityIssue(Record):
    issue_id: int
    run_id: UUID | None
    dataset_key: str | None
    severity: str
    issue_code: str
    detected_at: datetime


class Lineage(Record):
    lineage_id: int
    source_asset: str
    target_asset: str
    transformation_version: str
    run_id: UUID | None
    created_at: datetime


class ModelEntry(Record):
    model_key: str
    owner_schema: str


class FieldCandidate(Record):
    source_path: str
    destination: str
    transform: str
    evidence: str
    approved: Literal[False]


class Mapping(Record):
    source: str
    source_file: str
    grain: str
    job: str
    status: Literal["candidate", "partial", "payload-blocked", "target-gap", "raw-only"]
    targets: list[str]
    blockers: list[str]
    field_candidates: list[FieldCandidate]
    enabled: Literal[False]
    fallback: str


class Schedule(Record):
    job: str
    mode: str
    local_time: str | None
    interval_minutes: int | None
    timezone: Literal["America/Detroit"]
    prerequisites: str
    enabled: Literal[False]


class DraftRegister(Record):
    version: str
    status: Literal["draft / disabled"]
    mappings: list[Mapping]
    schedules: list[Schedule]


class MappingResponse(Record):
    version: str
    status: Literal["draft / disabled"]
    mappings: list[Mapping]


class ScheduleResponse(Record):
    version: str
    status: Literal["draft / disabled"]
    schedules: list[Schedule]


class Readiness(Record):
    status: Literal["ok"]
    database: Literal["golfdb_plus"]
    read_only: Literal[True]


def query(sql: str, args: tuple = ()) -> list[dict]:
    """One short read-only transaction; no connection or SQL errors exposed to clients."""
    dsn = os.environ.get("DATA_OPS_DATABASE_URL")
    if not dsn:
        raise HTTPException(status_code=503, detail="Data Operations database is not configured")
    # psycopg's bundled libpq may have a different default trust-store path from
    # the hosting container. Use Python's resolved OS CA bundle explicitly.
    # Never fall back to unverified TLS or permit hostname mismatches.
    ca_file = ssl.get_default_verify_paths().cafile
    if not ca_file or not os.path.isfile(ca_file):
        logger.warning("Data Operations unavailable: host CA bundle not found")
        raise HTTPException(status_code=503, detail="Data Operations TLS trust store unavailable")
    stage = "connect"
    try:
        with psycopg.connect(dsn, connect_timeout=8, row_factory=dict_row,
                             sslmode="verify-full", sslrootcert=ca_file) as conn:
            # A single explicit read-only transaction is compatible with the Neon pooler.
            stage = "transaction"
            conn.read_only = True
            with conn.cursor() as cursor:
                cursor.execute("SET LOCAL statement_timeout = '8s'")
                cursor.execute(sql, args)
                return cursor.fetchall()
    except psycopg.Error as exc:
        # Log only the class; avoid leaking DSN, SQL values, or server error detail.
        detail = str(exc).lower()
        markers = {"tls_certificate": ("certificate", "sslrootcert", "ssl error"),
                   "authentication": ("authentication", "password", "role"),
                   "dns": ("resolve", "name resolution", "getaddrinfo"),
                   "network": ("timeout", "refused", "network", "unreachable"),
                   "channel_binding": ("channel binding", "channel_binding"),
                   "endpoint": ("endpoint", "pooler", "database does not exist")}
        category = next((label for label, words in markers.items() if any(word in detail for word in words)), "other")
        logger.warning("Data Operations unavailable stage=%s category=%s class=%s sqlstate=%s",
                       stage, category, type(exc).__name__, exc.sqlstate or "none")
        raise HTTPException(status_code=503, detail="Data Operations database unavailable") from None


def register() -> DraftRegister:
    """Draft mappings and schedules remain private runtime configuration, never active jobs."""
    raw = os.environ.get("DATA_OPS_REGISTER_JSON")
    if not raw:
        raise HTTPException(status_code=503, detail="Draft register is not configured")
    try:
        return DraftRegister.model_validate(json.loads(raw))
    except (ValueError, ValidationError):
        logger.warning("Data Operations draft register failed validation")
        raise HTTPException(status_code=503, detail="Draft register is invalid") from None


@router.get("/readiness", response_model=Readiness)
def readiness() -> Readiness:
    row = query("SELECT current_database() AS database, current_setting('transaction_read_only')='on' AS read_only")[0]
    if row != {"database": "golfdb_plus", "read_only": True}:
        raise HTTPException(status_code=503, detail="Unexpected database or transaction mode")
    return Readiness(status="ok", database="golfdb_plus", read_only=True)


@router.get("/schema", response_model=SchemaMap)
def schema_map() -> SchemaMap:
    """Live schema structure; row counts are estimates, not full scans."""
    rows = query("""
        SELECT n.nspname AS schema_name, c.relname AS table_name,
               COALESCE(s.n_live_tup, CASE WHEN c.reltuples >= 0 THEN c.reltuples::bigint END) AS estimated_rows,
               COALESCE((SELECT jsonb_agg(jsonb_build_object('name', a.attname, 'type',
                   pg_catalog.format_type(a.atttypid,a.atttypmod), 'nullable', NOT a.attnotnull)
                   ORDER BY a.attnum)
                 FROM pg_catalog.pg_attribute a
                 WHERE a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped), '[]'::jsonb) AS columns,
               COALESCE((SELECT jsonb_agg(jsonb_build_object('type', k.contype, 'name', k.conname,
                   'definition', pg_catalog.pg_get_constraintdef(k.oid)) ORDER BY k.conname)
                 FROM pg_catalog.pg_constraint k
                 WHERE k.conrelid=c.oid AND k.contype IN ('p','f','u','c','x')), '[]'::jsonb) AS constraints
        FROM pg_catalog.pg_class c
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        LEFT JOIN pg_catalog.pg_stat_user_tables s ON s.relid=c.oid
        WHERE n.nspname=ANY(%s) AND c.relkind IN ('r','p')
        ORDER BY n.nspname,c.relname
        """, (SCHEMAS,))
    return SchemaMap(tables=[Table(name=f"{r['schema_name']}.{r['table_name']}",
                                   schema_name=r["schema_name"], estimated_rows=r["estimated_rows"],
                                   columns=r["columns"], constraints=r["constraints"]) for r in rows])


@router.get("/sources", response_model=list[Source])
def sources() -> list[dict]:
    return query("SELECT source_key, source_kind, enabled FROM ingestion.source_registry ORDER BY source_key")


@router.get("/datasets", response_model=list[Dataset])
def datasets(limit: Limit = 100, offset: Offset = 0) -> list[dict]:
    return query("SELECT dataset_key,source_key,entity_type,grain,enabled FROM ingestion.dataset ORDER BY dataset_key LIMIT %s OFFSET %s", (limit, offset))


@router.get("/runs", response_model=list[Run])
def runs(limit: Limit = 50, offset: Offset = 0) -> list[dict]:
    return query("SELECT run_id,source_key,status,started_at,finished_at FROM ingestion.collection_run ORDER BY started_at DESC,run_id LIMIT %s OFFSET %s", (limit, offset))


@router.get("/quality", response_model=list[QualityIssue])
def quality(limit: Limit = 50, offset: Offset = 0) -> list[dict]:
    return query("SELECT issue_id,run_id,dataset_key,severity,issue_code,detected_at FROM data_quality.validation_issue ORDER BY detected_at DESC,issue_id DESC LIMIT %s OFFSET %s", (limit, offset))


@router.get("/lineage", response_model=list[Lineage])
def lineage(limit: Limit = 50, offset: Offset = 0) -> list[dict]:
    return query("SELECT lineage_id,source_asset,target_asset,transformation_version,run_id,created_at FROM lineage.asset_lineage ORDER BY created_at DESC,lineage_id DESC LIMIT %s OFFSET %s", (limit, offset))


@router.get("/models", response_model=list[ModelEntry])
def models(limit: Limit = 100, offset: Offset = 0) -> list[dict]:
    return query("SELECT model_key,owner_schema FROM model_registry.model ORDER BY model_key LIMIT %s OFFSET %s", (limit, offset))


@router.get("/mappings", response_model=MappingResponse)
def mappings() -> MappingResponse:
    draft = register()
    return MappingResponse(version=draft.version, status=draft.status, mappings=draft.mappings)


@router.get("/schedules", response_model=ScheduleResponse)
def schedules() -> ScheduleResponse:
    draft = register()
    return ScheduleResponse(version=draft.version, status=draft.status, schedules=draft.schedules)
