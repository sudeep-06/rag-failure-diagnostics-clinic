"""SQL storage for saved diagnoses (SQLite or PostgreSQL)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    select,
)
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.pool import StaticPool

metadata = MetaData()

diagnoses = Table(
    "diagnoses",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("workspace", String(128), nullable=False, index=True),
    Column("title", String(512), nullable=False, default=""),
    Column("primary_pattern_id", String(16), nullable=False, default=""),
    Column("primary_pattern_name", String(256), nullable=False, default=""),
    Column("confidence", String(32), nullable=False, default=""),
    Column("severity", String(32), nullable=False, default=""),
    Column("llm_provider", String(128), nullable=False, default=""),
    Column("llm_model", String(256), nullable=False, default=""),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column("payload_json", JSON, nullable=False),
    Column("report_html", Text, nullable=False, default=""),
    Column("report_markdown", Text, nullable=False, default=""),
)

SUMMARY_COLUMNS = (
    diagnoses.c.id,
    diagnoses.c.workspace,
    diagnoses.c.title,
    diagnoses.c.primary_pattern_id,
    diagnoses.c.primary_pattern_name,
    diagnoses.c.confidence,
    diagnoses.c.severity,
    diagnoses.c.llm_provider,
    diagnoses.c.llm_model,
    diagnoses.c.created_at,
)


@lru_cache(maxsize=8)
def get_engine(db_url: str) -> Engine:
    """Create (and cache) an engine, and make sure the tables exist."""
    url = (db_url or "").strip()
    if not url:
        raise ValueError("Database URL is required.")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]

    parsed = make_url(url)
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if parsed.get_backend_name() == "sqlite":
        if parsed.database and parsed.database != ":memory:":
            parent = os.path.dirname(os.path.abspath(parsed.database))
            if parent:
                os.makedirs(parent, exist_ok=True)
        kwargs["connect_args"] = {"check_same_thread": False}
        if not parsed.database or parsed.database == ":memory:":
            kwargs["poolclass"] = StaticPool

    engine = create_engine(url, **kwargs)
    metadata.create_all(engine)
    return engine


def save_diagnosis(engine: Engine, workspace: str, payload: dict[str, Any]) -> int:
    """Save a completed diagnosis and return its id."""
    meta = payload.get("metadata") or {}
    diagnosis = payload.get("diagnosis") or {}
    stored_payload = {
        key: value
        for key, value in payload.items()
        if key not in ("report_html", "report_markdown")
    }
    with engine.begin() as conn:
        result = conn.execute(
            diagnoses.insert().values(
                workspace=workspace,
                title=str(meta.get("title") or "RAG failure diagnosis")[:512],
                primary_pattern_id=str(
                    diagnosis.get("primary_pattern") or meta.get("primary_id") or ""
                )[:16],
                primary_pattern_name=str(
                    meta.get("primary_name") or ""
                )[:256],
                confidence=str(diagnosis.get("confidence") or meta.get("confidence") or "")[:32],
                severity=str(diagnosis.get("severity") or meta.get("severity") or "")[:32],
                llm_provider=str(meta.get("llm_provider") or "")[:128],
                llm_model=str(meta.get("llm_model") or "")[:256],
                payload_json=stored_payload,
                report_html=str(payload.get("report_html") or ""),
                report_markdown=str(payload.get("report_markdown") or ""),
            )
        )
        return int(result.inserted_primary_key[0])


def list_diagnoses(engine: Engine, workspace: str) -> list[dict[str, Any]]:
    stmt = (
        select(*SUMMARY_COLUMNS)
        .where(diagnoses.c.workspace == workspace)
        .order_by(diagnoses.c.created_at.desc(), diagnoses.c.id.desc())
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [dict(row) for row in rows]


def get_diagnosis(engine: Engine, workspace: str, diagnosis_id: int) -> dict[str, Any] | None:
    stmt = select(diagnoses).where(
        diagnoses.c.id == diagnosis_id, diagnoses.c.workspace == workspace
    )
    with engine.connect() as conn:
        row = conn.execute(stmt).mappings().first()
    if row is None:
        return None
    record = dict(row)
    payload = record.pop("payload_json") or {}
    if not isinstance(payload, dict):
        payload = {}
    payload = {
        **payload,
        "report_html": record.get("report_html") or "",
        "report_markdown": record.get("report_markdown") or "",
    }
    record["payload"] = payload
    return record


def delete_diagnosis(engine: Engine, workspace: str, diagnosis_id: int) -> bool:
    with engine.begin() as conn:
        result = conn.execute(
            delete(diagnoses).where(
                diagnoses.c.id == diagnosis_id, diagnoses.c.workspace == workspace
            )
        )
        return result.rowcount > 0


def delete_all_diagnoses(engine: Engine, workspace: str) -> int:
    with engine.begin() as conn:
        result = conn.execute(delete(diagnoses).where(diagnoses.c.workspace == workspace))
        return int(result.rowcount or 0)


def count_diagnoses(engine: Engine, workspace: str) -> int:
    with engine.connect() as conn:
        value = conn.execute(
            select(func.count(diagnoses.c.id)).where(diagnoses.c.workspace == workspace)
        ).scalar()
    return int(value or 0)
