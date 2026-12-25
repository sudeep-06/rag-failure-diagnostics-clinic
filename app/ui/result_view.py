"""Shared diagnosis view: stat cards, triage panel, detail tabs and downloads."""

from __future__ import annotations

import json
import re
from typing import Any

import streamlit as st

from app import report
from .common import esc

STORED_HTML_KEYS = ("report_html", "report_markdown")


def clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Payload without generated report text (for JSON export)."""
    return {key: value for key, value in payload.items() if key not in STORED_HTML_KEYS}


def slugify(value: Any) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return slug[:60] or "diagnosis"


def _level_class(value: Any) -> str:
    return report.level_class(value)


def _list_body(items: Any, empty: str = "Not provided") -> str:
    items = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not items:
        return f'<p class="info-text muted-text">{esc(empty)}</p>'
    return '<ul class="info-list">' + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def _numbered_body(items: Any, empty: str = "Not provided") -> str:
    items = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not items:
        return f'<p class="info-text muted-text">{esc(empty)}</p>'
    return '<ol class="info-list">' + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ol>"


def _card(title: str, body_html: str) -> str:
    return f'<div class="card"><h4>{esc(title)}</h4>{body_html}</div>'


def _pre_body(text: Any, empty: str = "Not provided") -> str:
    cleaned = str(text or "").strip()
    if not cleaned:
        return f'<p class="info-text muted-text">{esc(empty)}</p>'
    return f'<pre class="pre-block">{esc(cleaned)}</pre>'


def _pattern_card(pattern: dict[str, Any]) -> str:
    return (
        f'<div class="card"><h4><span class="pid">{esc(pattern.get("id"))}</span> '
        f'{esc(pattern.get("name"))}</h4><p>{esc(pattern.get("summary"))}</p></div>'
        + _card("Symptoms", _list_body(pattern.get("symptoms") or []))
        + _card("Likely causes", _list_body(pattern.get("causes") or []))
        + _card("Structural fixes from the pattern", _list_body(pattern.get("fixes") or []))
        + _card("Diagnostic checks", _list_body(pattern.get("checks") or []))
    )


def _hints_html(payload: dict[str, Any]) -> str:
    hints = payload.get("local_hints") or []
    if not hints:
        return '<p class="info-text muted-text">No strong local keyword hints were found.</p>'
    chips = "".join(
        f'<span class="hint-chip">{esc(hint.get("id"))} · {esc(hint.get("name"))} '
        f'(score {int(hint.get("score") or 0)})</span>'
        for hint in hints
    )
    matched_rows = "".join(
        f"<li><strong>{esc(hint.get('id'))}</strong> — {esc(hint.get('name'))}: "
        f"matched {esc(', '.join(hint.get('matched') or []))}</li>"
        for hint in hints
    )
    return f'<div class="chip-row">{chips}</div><ul class="info-list">{matched_rows}</ul>'


def _triage_html(payload: dict[str, Any]) -> str:
    meta = payload.get("metadata") or {}
    diagnosis = payload.get("diagnosis") or {}
    pattern = payload.get("pattern") or {}
    hints = payload.get("local_hints") or []
    secondary = payload.get("secondary_details") or []
    primary_id = str(diagnosis.get("primary_pattern") or meta.get("primary_id") or "")
    primary_name = str(pattern.get("name") or meta.get("primary_name") or primary_id)
    confidence = str(diagnosis.get("confidence") or meta.get("confidence") or "Medium")
    severity = str(diagnosis.get("severity") or meta.get("severity") or "Medium")
    description = report.short(meta.get("description") or "", 320)

    chips = (
        f'<span class="badge {_level_class(confidence)}">Confidence: {esc(confidence)}</span> '
        f'<span class="badge {_level_class(severity)}">Severity: {esc(severity)}</span> '
        f'<span class="badge kind">{len(hints)} local hint(s)</span>'
    )
    if secondary:
        chips += ' <span class="badge kind">Secondary: ' + esc(
            ", ".join(str(item.get("id")) for item in secondary)
        ) + "</span>"

    hint_chips = (
        "".join(
            f'<span class="hint-chip">{esc(hint.get("id"))} · {esc(", ".join(hint.get("matched") or []))}</span>'
            for hint in hints
        )
        or '<span class="muted-text">No strong local keyword hints.</span>'
    )

    return f"""
<div class="triage-panel">
  <div class="tp-kicker">Diagnosis at a glance</div>
  <h3><span class="pid">{esc(primary_id)}</span> {esc(primary_name)}</h3>
  <p class="tp-desc">{esc(description or "No failure description was stored.")}</p>
  <div class="chip-row">{chips}</div>
  <div class="chip-row">{hint_chips}</div>
  <div class="tp-grid">
    <div class="tp-col">
      <h4>Why this pattern</h4>
      {_list_body(diagnosis.get("reasoning") or [], "No reasoning was returned.")}
    </div>
    <div class="tp-col">
      <h4>Minimal structural fix</h4>
      <div class="tp-fix">{_numbered_body(diagnosis.get("structural_fix") or [], "No structural fix was returned.")}</div>
    </div>
  </div>
</div>"""


def render_result(payload: dict[str, Any], key_prefix: str = "result") -> None:
    """Render a completed diagnosis payload inside Streamlit."""
    if not isinstance(payload, dict) or payload.get("status") == "error":
        st.error(str((payload or {}).get("error") or "No diagnosis data to show."))
        return

    meta = payload.get("metadata") or {}
    diagnosis = payload.get("diagnosis") or {}
    pattern = payload.get("pattern") or {}
    hints = payload.get("local_hints") or []
    title = str(meta.get("title") or "RAG failure diagnosis")
    primary_id = str(diagnosis.get("primary_pattern") or meta.get("primary_id") or "")
    primary_name = str(pattern.get("name") or meta.get("primary_name") or primary_id)
    confidence = str(diagnosis.get("confidence") or meta.get("confidence") or "Medium")
    severity = str(diagnosis.get("severity") or meta.get("severity") or "Medium")
    severity_color = {
        "Critical": "#c4271e",
        "High": "#c4271e",
        "Medium": "#b26a00",
        "Low": "#1a8f3a",
    }.get(severity, "#b26a00")
    hint_ids = ", ".join(str(hint.get("id")) for hint in hints) or "No strong hints"

    st.markdown(
        f"""
<div class="stat-grid">
  <div class="stat-card"><div class="stat-label">Primary pattern</div>
    <div class="stat-value">{esc(primary_id)}</div>
    <div class="stat-sub">{esc(report.short(primary_name, 60))}</div></div>
  <div class="stat-card"><div class="stat-label">Confidence</div>
    <div class="stat-value">{esc(confidence)}</div>
    <div class="stat-sub">Diagnosis Agent</div></div>
  <div class="stat-card"><div class="stat-label">Severity</div>
    <div class="stat-value" style="color:{severity_color}">{esc(severity)}</div>
    <div class="stat-sub">User impact</div></div>
  <div class="stat-card"><div class="stat-label">Local hints</div>
    <div class="stat-value">{len(hints)}</div>
    <div class="stat-sub">{esc(hint_ids)}</div></div>
</div>""",
        unsafe_allow_html=True,
    )

    slug = slugify(title)
    report_html = str(payload.get("report_html") or "")
    if not report_html:
        report_html = report.build_report_html(clean_payload(payload))
    report_markdown = str(payload.get("report_markdown") or "")
    if not report_markdown:
        report_markdown = report.build_markdown(clean_payload(payload))
    json_data = json.dumps(clean_payload(payload), indent=2, ensure_ascii=False, default=str)

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.download_button(
            "Download report (HTML)",
            data=report_html.encode("utf-8"),
            file_name=f"{slug}-faultline-report.html",
            mime="text/html",
            key=f"{key_prefix}_download_report",
            width="stretch",
        )
    with col_b:
        st.download_button(
            "Download Markdown",
            data=report_markdown.encode("utf-8"),
            file_name=f"{slug}-faultline-summary.md",
            mime="text/markdown",
            key=f"{key_prefix}_download_markdown",
            width="stretch",
        )
    with col_c:
        st.download_button(
            "Download JSON data",
            data=json_data.encode("utf-8"),
            file_name=f"{slug}-faultline-diagnosis.json",
            mime="application/json",
            key=f"{key_prefix}_download_json",
            width="stretch",
        )

    warnings = payload.get("warnings") or []
    if warnings:
        st.warning("Notes from this run: " + " ".join(f"• {item}" for item in warnings))

    st.markdown(_triage_html(payload), unsafe_allow_html=True)

    tabs = st.tabs(
        ["Diagnosis", "Structural fix", "Pattern reference", "Input", "Agent trace"]
    )
    with tabs[0]:
        st.markdown(
            _card(
                f"{primary_id} · {primary_name}",
                f'<p>{esc(pattern.get("summary") or "No pattern summary is available.")}</p>',
            )
            + _card(
                "Secondary candidates",
                "".join(
                    f'<div class="card" style="margin-bottom:0.5rem"><h4><span class="pid">{esc(item.get("id"))}</span> '
                    f'{esc(item.get("name"))}</h4><p>{esc(item.get("summary"))}</p></div>'
                    for item in (payload.get("secondary_details") or [])
                )
                or '<p class="info-text muted-text">No secondary patterns were suggested.</p>',
            )
            + _card("Reasoning", _list_body(diagnosis.get("reasoning") or [], "No reasoning was returned."))
            + _card("Missing information for a firmer diagnosis", _list_body(diagnosis.get("missing_information") or []))
            + _card("Local keyword hints", _hints_html(payload)),
            unsafe_allow_html=True,
        )
    with tabs[1]:
        st.markdown(
            _card("Minimal structural fix", _numbered_body(diagnosis.get("structural_fix") or [], "No structural fix was returned."))
            + _card("Verification steps", _numbered_body(diagnosis.get("verification_steps") or [], "No verification steps were returned."))
            + _card("Diagnostic checks", _list_body(pattern.get("checks") or [])),
            unsafe_allow_html=True,
        )
    with tabs[2]:
        st.markdown(
            _pattern_card(pattern)
            if pattern
            else '<p class="info-text muted-text">No pattern reference is available.</p>',
            unsafe_allow_html=True,
        )
    with tabs[3]:
        st.markdown(
            '<div class="section-title" style="margin-top:0">Failure description</div>'
            + _pre_body(meta.get("description"), "No failure description was stored.")
            + '<div class="section-title">Logs, prompt or example output</div>'
            + _pre_body(meta.get("context"), "No logs or extra context were provided."),
            unsafe_allow_html=True,
        )
    with tabs[4]:
        trace = payload.get("trace") or []
        if not trace:
            st.markdown(
                '<p class="info-text muted-text">No agent trace is available for this diagnosis.</p>',
                unsafe_allow_html=True,
            )
        for entry in trace:
            status = str(entry.get("status") or "ok")
            mark = "complete" if status == "ok" else "failed"
            with st.expander(f"{entry.get('agent') or 'Agent'} · {mark}", expanded=False):
                if entry.get("summary"):
                    st.markdown(str(entry.get("summary")))
                data = entry.get("data")
                if data is not None:
                    st.code(
                        json.dumps(data, indent=2, ensure_ascii=False, default=str),
                        language="json",
                    )
