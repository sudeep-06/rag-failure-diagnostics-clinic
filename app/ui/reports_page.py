"""Reports page: saved diagnosis history, open, delete and view."""

from __future__ import annotations

import streamlit as st

from app import report, store
from .common import (
    build_settings,
    esc,
    go,
    render_empty_card,
    render_page_head,
    set_flash,
)
from .result_view import render_result


def _severity_class(value: str) -> str:
    return report.level_class(value)


def _created_label(value: object) -> str:
    text = str(value or "").replace("T", " ")
    return text[:16] or "Unknown time"


def _render_saved_diagnosis(engine, workspace: str, open_id: int) -> None:
    if st.button("← Back to saved reports", key="report_back"):
        st.session_state["open_report_id"] = None
        st.rerun()
    record = store.get_diagnosis(engine, workspace, open_id)
    if record is None:
        st.session_state["open_report_id"] = None
        st.warning(
            "That diagnosis was not found. It may have been deleted or it is in another workspace."
        )
        return
    payload = record.get("payload") or {}
    payload["saved_id"] = record.get("id")
    meta = payload.get("metadata") or {}
    meta.setdefault("title", record.get("title") or "RAG failure diagnosis")
    primary_id = str(record.get("primary_pattern_id") or "")
    primary_name = str(record.get("primary_pattern_name") or "")
    confidence = str(record.get("confidence") or "Medium")
    severity = str(record.get("severity") or "Medium")
    st.markdown(
        f'<div class="page-head"><div class="eyebrow">Saved diagnosis</div>'
        f"<h1>{esc(record.get('title') or 'RAG failure diagnosis')}</h1>"
        f"<p>{esc(primary_id)} — {esc(primary_name)} · Confidence {esc(confidence)} · "
        f"Severity {esc(severity)} · saved {esc(_created_label(record.get('created_at')))} · "
        f"workspace {esc(workspace)}</p></div>",
        unsafe_allow_html=True,
    )
    render_result(payload, key_prefix="saved")


def render_reports() -> None:
    settings = build_settings()
    try:
        engine = store.get_engine(settings.db_url)
    except Exception as exc:  # noqa: BLE001
        render_page_head("Library", "Saved diagnoses", "Completed diagnoses are saved here.")
        st.error(f"Could not open the diagnosis library: {exc}")
        st.caption("Check the database URL in Settings → Storage & workspace.")
        return

    open_id = st.session_state.get("open_report_id")
    if open_id is not None:
        try:
            numeric_id = int(open_id)
        except (TypeError, ValueError):
            numeric_id = None
        if numeric_id is not None:
            _render_saved_diagnosis(engine, settings.workspace, numeric_id)
            return
        st.session_state["open_report_id"] = None

    render_page_head(
        "Library",
        "Saved diagnoses",
        "Every completed diagnosis is saved to your workspace. Open one to review, download or delete it.",
    )

    try:
        rows = store.list_diagnoses(engine, settings.workspace)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not read saved diagnoses: {exc}")
        return

    if not rows:
        render_empty_card(
            "No saved diagnoses yet",
            "Run the clinic on the Diagnose page. The completed diagnosis will appear here and stay after a restart when you use a database.",
        )
        if st.button("Start a diagnosis", key="reports_empty_run", type="primary"):
            go("diagnose")
        return

    st.caption(
        f"{len(rows)} diagnosis record(s) in workspace '{settings.workspace}' · database: "
        f"{engine.url.render_as_string(hide_password=True)}"
    )

    for row in rows:
        report_id = int(row["id"])
        title = str(row.get("title") or "RAG failure diagnosis")
        primary_id = str(row.get("primary_pattern_id") or "")
        primary_name = str(row.get("primary_pattern_name") or "")
        confidence = str(row.get("confidence") or "Medium")
        severity = str(row.get("severity") or "Medium")
        with st.container(border=True):
            col_main, col_badges, col_actions = st.columns(
                [3.2, 1.8, 1.15], vertical_alignment="center"
            )
            with col_main:
                st.markdown(
                    f'<div class="report-title">{esc(title)}</div>'
                    f'<div class="doc-meta">{esc(primary_id)} — {esc(primary_name)} · '
                    f'Confidence {esc(confidence)} · {esc(row.get("llm_provider") or "")} · '
                    f'{esc(_created_label(row.get("created_at")))}</div>',
                    unsafe_allow_html=True,
                )
            with col_badges:
                st.markdown(
                    f'<span class="pid">{esc(primary_id)}</span> '
                    f'<span class="badge {_severity_class(severity)}">Severity: {esc(severity)}</span>',
                    unsafe_allow_html=True,
                )
            with col_actions:
                if st.button(
                    "Open",
                    key=f"open_report_{report_id}",
                    type="primary",
                    width="stretch",
                ):
                    st.session_state["open_report_id"] = report_id
                    st.rerun()
                if st.button(
                    "Delete",
                    key=f"delete_report_{report_id}",
                    width="stretch",
                ):
                    try:
                        deleted = store.delete_diagnosis(engine, settings.workspace, report_id)
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Could not delete the diagnosis: {exc}")
                    else:
                        if st.session_state.get("open_report_id") == report_id:
                            st.session_state["open_report_id"] = None
                        set_flash(
                            "Diagnosis deleted."
                            if deleted
                            else "The diagnosis was already removed.",
                            "info" if not deleted else "success",
                        )
                        st.rerun()
