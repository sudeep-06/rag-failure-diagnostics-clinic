"""Deterministic HTML and Markdown diagnosis reports."""

from __future__ import annotations

import html
from typing import Any

BADGE_CLASSES = {
    "critical": "high",
    "high": "high",
    "medium": "medium",
    "low": "low",
}


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def short(text: Any, limit: int = 400) -> str:
    cleaned = " ".join(str(text or "").split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1].rstrip() + "…"


def level_class(value: Any) -> str:
    return BADGE_CLASSES.get(str(value or "").strip().lower(), "medium")


def _list_html(items: list[str], empty: str = "Not provided") -> str:
    items = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not items:
        return f'<p class="muted">{esc(empty)}</p>'
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def _numbered_html(items: list[str], empty: str = "Not provided") -> str:
    items = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not items:
        return f'<p class="muted">{esc(empty)}</p>'
    return "<ol>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ol>"


def _pattern_cards(pattern: dict[str, Any] | None) -> str:
    if not pattern:
        return '<p class="muted">No pattern reference is available.</p>'
    return f"""
<div class="card">
  <h4><span class="pid">{esc(pattern.get("id"))}</span> {esc(pattern.get("name"))}</h4>
  <p>{esc(pattern.get("summary"))}</p>
  <div class="grid">
    <div><h3>Symptoms</h3>{_list_html(pattern.get("symptoms") or [])}</div>
    <div><h3>Likely causes</h3>{_list_html(pattern.get("causes") or [])}</div>
    <div><h3>Structural fixes</h3>{_list_html(pattern.get("fixes") or [])}</div>
    <div><h3>Diagnostic checks</h3>{_list_html(pattern.get("checks") or [])}</div>
  </div>
</div>"""


REPORT_CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #f5f5f7; color: #1d1d1f; line-height: 1.55;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased; }
.page { max-width: 920px; margin: 0 auto; padding: 36px 22px 60px; }
.cover { background: #ffffff; border: 1px solid rgba(0,0,0,0.06); border-radius: 24px;
  padding: 34px 36px; margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.04); }
.kicker { color: #0071e3; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; }
h1 { font-size: 32px; letter-spacing: -0.035em; margin: 8px 0 6px; line-height: 1.12; }
h2 { font-size: 21px; letter-spacing: -0.02em; margin: 0 0 12px; }
h3 { font-size: 14px; margin: 16px 0 6px; }
.sub { color: #6e6e73; font-size: 15px; margin: 0; }
.meta { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }
.pill { background: #f0f2f5; border: 1px solid rgba(0,0,0,0.05); border-radius: 999px;
  padding: 5px 12px; font-size: 12px; font-weight: 600; color: #3a3a3c; }
.pill.good { color: #1a8f3a; background: rgba(52,199,89,0.12); }
.pill.medium { color: #a86300; background: rgba(255,159,10,0.14); }
.pill.high { color: #c4271e; background: rgba(255,59,48,0.10); }
section { background: #ffffff; border: 1px solid rgba(0,0,0,0.06); border-radius: 22px;
  padding: 26px 30px; margin-bottom: 18px; box-shadow: 0 8px 24px rgba(0,0,0,0.035); }
p { margin: 0 0 10px; font-size: 14px; color: #3a3a3c; }
.muted { color: #86868b; }
ul, ol { margin: 6px 0 12px; padding-left: 22px; }
li { margin-bottom: 5px; font-size: 14px; color: #3a3a3c; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card { background: #f5f5f7; border: 1px solid rgba(0,0,0,0.04); border-radius: 16px; padding: 16px 18px; margin-bottom: 10px; }
.card h4 { margin: 0 0 6px; font-size: 15px; }
.card p { margin: 0 0 6px; font-size: 13px; }
.pid { display: inline-block; background: #0071e3; color: #fff; border-radius: 999px;
  padding: 2px 9px; font-size: 11px; font-weight: 700; margin-right: 4px; }
.badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.badge.high { color: #c4271e; background: rgba(255,59,48,0.10); }
.badge.medium { color: #a86300; background: rgba(255,159,10,0.14); }
.badge.low { color: #1a8f3a; background: rgba(52,199,89,0.12); }
.hint { display: inline-block; background: #eef4ff; color: #0a4fd0; border-radius: 999px;
  padding: 4px 10px; font-size: 12px; font-weight: 600; margin: 0 6px 6px 0; }
pre { background: #f5f5f7; border: 1px solid rgba(0,0,0,0.05); border-radius: 14px;
  padding: 14px 16px; font-size: 12.5px; line-height: 1.55; white-space: pre-wrap;
  overflow-wrap: anywhere; color: #3a3a3c; margin: 6px 0 12px; }
.warnings { background: rgba(255,159,10,0.10); border: 1px solid rgba(255,159,10,0.22); border-radius: 16px; padding: 14px 18px; margin-bottom: 18px; }
.warnings p { margin: 0 0 4px; color: #8a5200; font-size: 13px; }
.disclaimer { color: #86868b; font-size: 12px; line-height: 1.6; margin-top: 20px; text-align: center; }
@media (max-width: 640px) { .grid { grid-template-columns: 1fr; } .cover, section { padding: 22px; } }
@media print { body { background: #fff; } section, .cover { box-shadow: none; } }
"""


def build_report_html(payload: dict[str, Any]) -> str:
    """Build the full self-contained HTML diagnosis report."""
    meta = payload.get("metadata") or {}
    diagnosis = payload.get("diagnosis") or {}
    pattern = payload.get("pattern") or {}
    secondary_details = payload.get("secondary_details") or []
    hints = payload.get("local_hints") or []
    primary_id = str(diagnosis.get("primary_pattern") or meta.get("primary_id") or "")
    primary_name = str(pattern.get("name") or meta.get("primary_name") or primary_id)
    confidence = str(diagnosis.get("confidence") or meta.get("confidence") or "Medium")
    severity = str(diagnosis.get("severity") or meta.get("severity") or "Medium")
    title = str(meta.get("title") or "RAG failure diagnosis")
    description = str(meta.get("description") or "")
    context = str(meta.get("context") or "")

    secondary_html = ""
    if secondary_details:
        secondary_html = "".join(
            f'<div class="card"><h4><span class="pid">{esc(item.get("id"))}</span> '
            f'{esc(item.get("name"))}</h4><p>{esc(item.get("summary"))}</p></div>'
            for item in secondary_details
        )
    else:
        secondary_html = '<p class="muted">No secondary patterns were suggested.</p>'

    hint_chips = "".join(
        f'<span class="hint">{esc(hint.get("id"))} · {esc(hint.get("name"))} '
        f'({int(hint.get("score") or 0)})</span>'
        for hint in hints
    )
    hint_html = hint_chips or '<p class="muted">No strong local keyword hints were found.</p>'
    if hints:
        hint_rows = "".join(
            f'<tr><td><strong>{esc(hint.get("id"))}</strong></td><td>{esc(hint.get("name"))}</td>'
            f'<td>{esc(", ".join(hint.get("matched") or []))}</td></tr>'
            for hint in hints
        )
        hint_table = (
            '<table class="table"><thead><tr><th>Pattern</th><th>Name</th><th>Matched keywords</th>'
            f"</tr></thead><tbody>{hint_rows}</tbody></table>"
        )
    else:
        hint_table = ""

    warnings_html = ""
    if payload.get("warnings"):
        warnings_html = '<div class="warnings">' + "".join(
            f"<p>Note: {esc(item)}</p>" for item in payload["warnings"]
        ) + "</div>"

    context_html = ""
    if context:
        context_html = f"<h3>Logs, prompt or example output</h3><pre>{esc(context)}</pre>"

    created = str(meta.get("created_at") or "")[:10]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — Faultline Diagnosis</title>
<style>{REPORT_CSS}</style>
</head>
<body>
<div class="page">
  <div class="cover">
    <div class="kicker">Faultline · RAG Failure Diagnostics</div>
    <h1>{esc(title)}</h1>
    <p class="sub">{esc(short(description, 320))}</p>
    <div class="meta">
      <span class="pill"><span class="pid">{esc(primary_id)}</span> {esc(primary_name)}</span>
      <span class="pill {level_class(confidence)}">Confidence: {esc(confidence)}</span>
      <span class="pill {level_class(severity)}">Severity: {esc(severity)}</span>
      <span class="pill">{esc(created)}</span>
      <span class="pill">{esc(meta.get("llm_provider") or "")} · {esc(meta.get("llm_model") or "")}</span>
    </div>
  </div>

  {warnings_html}

  <section>
    <h2>Diagnosis</h2>
    <div class="card">
      <h4><span class="pid">{esc(primary_id)}</span> {esc(primary_name)}</h4>
      <p>{esc(pattern.get("summary") or "No pattern summary is available.")}</p>
      <p><span class="badge {level_class(confidence)}">Confidence: {esc(confidence)}</span>
      <span class="badge {level_class(severity)}" style="margin-left:6px">Severity: {esc(severity)}</span></p>
    </div>
    <h3>Secondary candidates</h3>
    {secondary_html}
    <h3>Reasoning</h3>
    {_list_html(diagnosis.get("reasoning") or [], "No reasoning was returned.")}
    <h3>Missing information for a firmer diagnosis</h3>
    {_list_html(diagnosis.get("missing_information") or [])}
  </section>

  <section>
    <h2>Minimal structural fix</h2>
    {_numbered_html(diagnosis.get("structural_fix") or [], "No structural fix was returned.")}
    <h3>Verification steps</h3>
    {_numbered_html(diagnosis.get("verification_steps") or [], "No verification steps were returned.")}
    <h3>Checks from the {esc(primary_id)} pattern</h3>
    {_list_html(pattern.get("checks") or [])}
  </section>

  <section>
    <h2>Pattern reference</h2>
    {_pattern_cards(pattern)}
  </section>

  <section>
    <h2>Local keyword hints</h2>
    <p class="muted">Deterministic hints from the description. These support the diagnosis; they are not a diagnosis on their own.</p>
    {hint_html}
    {hint_table}
  </section>

  <section>
    <h2>Failure input</h2>
    <pre>{esc(description)}</pre>
    {context_html}
  </section>

  <p class="disclaimer">Faultline output is an LLM-assisted hypothesis, not an authoritative root-cause determination.
Validate it against traces, retrieval logs, source documents and reproducible tests. This is not incident response or production observability.</p>
</div>
</body>
</html>"""


def build_markdown(payload: dict[str, Any]) -> str:
    """Build a compact Markdown diagnosis report."""
    meta = payload.get("metadata") or {}
    diagnosis = payload.get("diagnosis") or {}
    pattern = payload.get("pattern") or {}
    hints = payload.get("local_hints") or []
    primary_id = str(diagnosis.get("primary_pattern") or meta.get("primary_id") or "")
    primary_name = str(pattern.get("name") or meta.get("primary_name") or "")
    title = str(meta.get("title") or "RAG failure diagnosis")

    def bullets(items: list[str], empty: str = "Not provided") -> list[str]:
        items = [str(item).strip() for item in (items or []) if str(item).strip()]
        return [f"- {item}" for item in items] if items else [f"- {empty}"]

    def numbered(items: list[str], empty: str = "Not provided") -> list[str]:
        items = [str(item).strip() for item in (items or []) if str(item).strip()]
        return [f"{index}. {item}" for index, item in enumerate(items, start=1)] if items else [f"- {empty}"]

    lines: list[str] = [
        f"# {title}",
        "",
        f"**Faultline · RAG Failure Diagnostics** · {meta.get('created_at', '')[:10]}",
        "",
        f"- **Primary pattern:** {primary_id} — {primary_name}",
        f"- **Confidence:** {diagnosis.get('confidence') or 'Medium'}",
        f"- **Severity:** {diagnosis.get('severity') or 'Medium'}",
    ]
    secondaries = payload.get("secondary_details") or []
    if secondaries:
        lines.append(
            "- **Secondary candidates:** "
            + ", ".join(f"{item.get('id')} — {item.get('name')}" for item in secondaries)
        )
    lines.extend(
        [
            f"- **Model:** {meta.get('llm_provider') or ''} · {meta.get('llm_model') or ''}",
            "",
            "## Failure description",
            "",
            str(meta.get("description") or "").strip() or "Not provided",
            "",
        ]
    )
    if meta.get("context"):
        lines.extend(["## Logs, prompt or example output", "", str(meta.get("context")).strip(), ""])
    lines.extend(["## Diagnosis", "", f"{primary_id}: {pattern.get('summary') or ''}", "", "### Reasoning", ""])
    lines.extend(bullets(diagnosis.get("reasoning") or [], "No reasoning was returned."))
    lines.extend(["", "### Missing information", ""])
    lines.extend(bullets(diagnosis.get("missing_information") or []))
    lines.extend(["", "## Minimal structural fix", ""])
    lines.extend(numbered(diagnosis.get("structural_fix") or [], "No structural fix was returned."))
    lines.extend(["", "## Verification steps", ""])
    lines.extend(numbered(diagnosis.get("verification_steps") or [], "No verification steps were returned."))
    lines.extend(["", "## Local keyword hints", ""])
    if hints:
        for hint in hints:
            lines.append(
                f"- {hint.get('id')} — {hint.get('name')} (score {hint.get('score')}; matched: {', '.join(hint.get('matched') or [])})"
            )
    else:
        lines.append("- No strong local keyword hints were found.")
    lines.extend(
        [
            "",
            "---",
            "Faultline output is an LLM-assisted hypothesis, not an authoritative root-cause determination. "
            "Validate it against traces, retrieval logs and reproducible tests.",
            "",
        ]
    )
    return "\n".join(lines)
