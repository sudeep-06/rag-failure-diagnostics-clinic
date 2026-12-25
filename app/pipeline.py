"""Faultline diagnosis pipeline: local pattern hints, Diagnosis Agent, report."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Iterator

from . import patterns, providers, report
from .settings import Settings

# ---------------------------------------------------------------------------
# Agent prompt
# ---------------------------------------------------------------------------

DIAGNOSIS_SYSTEM_PROMPT = """
You are the Diagnosis Agent at Faultline, a clinic for LLM and RAG failures.
A user describes a failure in their RAG or LLM system. Map it to the reusable
failure patterns P01-P12 listed below.

Rules:
1. Choose exactly ONE primary_pattern id from P01 to P12.
2. Optionally choose up to TWO secondary_patterns from P01 to P12. Do not repeat the primary id.
3. Set confidence to High, Medium or Low.
4. Set severity to Critical, High, Medium or Low, based on user impact.
5. Give 2-5 short reasoning points that connect the description to the pattern.
6. Propose a MINIMAL structural fix as 3-5 concrete actions about retrieval, indexing,
   routing, evaluation, tooling or infrastructure. Avoid generic advice such as
   "add more context" or "use a better model".
7. Give 2-4 verification_steps that would confirm the fix works.
8. List missing_information: details the user should add for a firmer diagnosis.
Do not invent pattern ids.

Return ONLY one valid JSON object with this exact shape:
{
  "primary_pattern": "P01",
  "confidence": "High | Medium | Low",
  "severity": "Critical | High | Medium | Low",
  "secondary_patterns": ["P06"],
  "reasoning": ["..."],
  "structural_fix": ["..."],
  "verification_steps": ["..."],
  "missing_information": ["..."]
}
Do not add markdown fences or text outside the JSON.

Failure patterns:
""".strip() + "\n" + patterns.pattern_context()

MAX_DESCRIPTION_CHARS = 8000
MAX_CONTEXT_CHARS = 6000


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from a model reply, tolerating code fences and prose."""
    cleaned = re.sub(r"```(?:json)?", "", str(text or ""), flags=re.IGNORECASE).replace("```", "")
    start = cleaned.find("{")
    if start < 0:
        raise ValueError("No JSON object found in the reply.")
    try:
        payload, _ = json.JSONDecoder().raw_decode(cleaned[start:])
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("The JSON value is not an object.")
    return payload


def _as_string_list(value: Any, limit: int = 20) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value] if value.strip() else []
    if not isinstance(value, (list, tuple)):
        return []
    items: list[str] = []
    for item in value:
        if isinstance(item, dict):
            text = " ".join(f"{key}: {val}" for key, val in item.items() if str(val).strip())
        else:
            text = " ".join(str(item).split())
        text = text[:900]
        if text and text not in items:
            items.append(text)
        if len(items) >= limit:
            break
    return items


def normalize_confidence(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text.startswith("high"):
        return "High"
    if text.startswith("low"):
        return "Low"
    return "Medium"


def normalize_severity(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text.startswith("critical"):
        return "Critical"
    if text.startswith("high"):
        return "High"
    if text.startswith("low"):
        return "Low"
    return "Medium"


def normalize_diagnosis(raw: dict[str, Any]) -> dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    primary = patterns.resolve_pattern_id(
        raw.get("primary_pattern") or raw.get("primary") or raw.get("pattern") or raw.get("pattern_id")
    )
    if not primary:
        raise ValueError("primary_pattern must be one of P01 to P12.")
    secondaries = patterns.clean_pattern_list(
        raw.get("secondary_patterns")
        or raw.get("secondary")
        or raw.get("secondary_candidates")
        or raw.get("alternatives"),
        exclude=primary,
    )
    return {
        "primary_pattern": primary,
        "confidence": normalize_confidence(raw.get("confidence")),
        "severity": normalize_severity(raw.get("severity")),
        "secondary_patterns": secondaries,
        "reasoning": _as_string_list(raw.get("reasoning")),
        "structural_fix": _as_string_list(
            raw.get("structural_fix") or raw.get("fixes") or raw.get("minimal_fix")
        ),
        "verification_steps": _as_string_list(
            raw.get("verification_steps") or raw.get("verification")
        ),
        "missing_information": _as_string_list(
            raw.get("missing_information") or raw.get("missing_info")
        ),
    }


def derive_title(description: str, label: str = "") -> str:
    """Use the optional label, or a short first line of the description."""
    label_text = " ".join(str(label or "").split())[:80]
    if label_text:
        return label_text
    for line in str(description or "").splitlines():
        cleaned = " ".join(line.split())
        if cleaned:
            return (cleaned[:67].rstrip() + "…") if len(cleaned) > 68 else cleaned
    return "RAG failure diagnosis"


def build_user_prompt(description: str, context: str, local_hints: list[dict[str, Any]]) -> str:
    lines = [
        "Diagnose this RAG or LLM failure using the pattern rules described above.",
        "",
        "Failure description:",
        description,
        "",
        "Logs, prompt or example output:",
        context or "Not provided",
        "",
        "Local keyword hints from a deterministic matcher (use as hints only, not as the answer):",
    ]
    if local_hints:
        for hint in local_hints:
            matched = ", ".join(hint.get("matched") or [])
            lines.append(f"- {hint.get('id')} {hint.get('name')} (score {hint.get('score')}; matched: {matched})")
    else:
        lines.append("- No strong keyword hints found.")
    lines.extend(["", "Return only the JSON object with the requested shape."])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Diagnosis agent
# ---------------------------------------------------------------------------


def run_diagnosis_agent(settings: Settings, user_prompt: str) -> tuple[dict[str, Any] | None, str | None]:
    """Ask the agent for a diagnosis. Retries once on invalid JSON or pattern id."""
    messages = [{"role": "user", "content": user_prompt}]
    last_error: str | None = None
    for attempt in range(2):
        try:
            raw_text = providers.complete_chat(
                settings,
                messages,
                system=DIAGNOSIS_SYSTEM_PROMPT,
                max_tokens=1800,
            )
        except Exception as exc:  # noqa: BLE001
            return None, str(exc)
        try:
            raw = parse_json_object(raw_text)
            normalize_diagnosis(raw)
            return raw, None
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            if attempt == 0:
                messages = [
                    {
                        "role": "user",
                        "content": (
                            user_prompt
                            + f"\n\nYour previous reply was rejected ({exc}). "
                            "Return ONLY one valid JSON object with the requested shape and a "
                            "primary_pattern id from P01 to P12."
                        ),
                    }
                ]
    return None, last_error or "The model did not return a valid diagnosis."


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------


def _error_payload(message: str, trace: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "status": "error",
        "error": message,
        "warnings": [],
        "trace": trace or [],
    }


def run_diagnosis(
    settings: Settings,
    description: str,
    context: str = "",
    label: str = "",
) -> Iterator[tuple[str, Any]]:
    """Run the diagnosis workflow. Yields status, step and final events."""
    description = "\n".join(str(description or "").strip().splitlines())[:MAX_DESCRIPTION_CHARS].strip()
    context = "\n".join(str(context or "").strip().splitlines())[:MAX_CONTEXT_CHARS].strip()
    label = " ".join(str(label or "").split())[:80]

    if not description:
        yield ("final", _error_payload("Describe the failure before you run the diagnosis."))
        return

    trace: list[dict[str, Any]] = []
    warnings: list[str] = []

    # 1. Local pattern hints --------------------------------------------------
    yield ("status", "Pattern Matcher is scanning the description for keyword hints…")
    local_hints = patterns.suggest_patterns(f"{description}\n{context}", limit=3)
    if local_hints:
        hint_ids = ", ".join(hint["id"] for hint in local_hints)
        hint_summary = f"Local keyword hints: {hint_ids}."
    else:
        hint_summary = "No strong local keyword hints found."
    trace.append(
        {
            "key": "hints",
            "agent": "Pattern Matcher",
            "status": "ok",
            "summary": hint_summary,
            "data": {"hints": local_hints},
        }
    )
    yield ("step", trace[-1])

    # 2. Diagnosis Agent ------------------------------------------------------
    yield ("status", "Diagnosis Agent is mapping the failure to patterns P01–P12…")
    raw, error = run_diagnosis_agent(settings, build_user_prompt(description, context, local_hints))
    if raw is None:
        trace.append(
            {
                "key": "diagnosis",
                "agent": "Diagnosis Agent",
                "status": "failed",
                "summary": str(error or "No diagnosis was returned."),
                "data": {"error": str(error or "")},
            }
        )
        yield ("step", trace[-1])
        details = f" {error}" if error else ""
        yield ("final", _error_payload(f"The diagnosis could not be completed.{details}", trace=trace))
        return

    try:
        diagnosis = normalize_diagnosis(raw)
    except Exception as exc:  # noqa: BLE001 - defensive; validated above
        yield ("final", _error_payload(f"The diagnosis could not be read. {exc}", trace=trace))
        return

    primary_id = diagnosis["primary_pattern"]
    primary = patterns.pattern_detail(primary_id) or {
        "id": primary_id,
        "name": primary_id,
        "summary": "",
        "symptoms": [],
        "causes": [],
        "fixes": [],
        "checks": [],
    }
    secondary_details = [
        detail
        for detail in (patterns.pattern_detail(item) for item in diagnosis["secondary_patterns"])
        if detail
    ]

    if local_hints and primary_id not in {hint["id"] for hint in local_hints}:
        warnings.append(
            f"Local keyword hints point to {', '.join(hint['id'] for hint in local_hints)}, "
            f"but the Diagnosis Agent chose {primary_id}. Review the reasoning before acting."
        )

    trace.append(
        {
            "key": "diagnosis",
            "agent": "Diagnosis Agent",
            "status": "ok",
            "summary": f"{primary_id} · {primary['name']} · {diagnosis['confidence']} confidence",
            "data": diagnosis,
        }
    )
    yield ("step", trace[-1])

    # 3. Report Builder -------------------------------------------------------
    yield ("status", "Report Builder is assembling the diagnosis report…")
    metadata = {
        "title": derive_title(description, label),
        "description": description,
        "context": context,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "llm_provider": settings.provider_label(),
        "llm_model": settings.effective_model(),
        "primary_id": primary_id,
        "primary_name": str(primary.get("name") or primary_id),
        "confidence": diagnosis["confidence"],
        "severity": diagnosis["severity"],
        "hints_count": len(local_hints),
    }
    payload: dict[str, Any] = {
        "status": "ok",
        "metadata": metadata,
        "diagnosis": diagnosis,
        "pattern": primary,
        "secondary_details": secondary_details,
        "local_hints": local_hints,
        "warnings": warnings,
        "trace": trace,
    }
    payload["report_html"] = report.build_report_html(payload)
    payload["report_markdown"] = report.build_markdown(payload)
    trace.append(
        {
            "key": "report",
            "agent": "Report Builder",
            "status": "ok",
            "summary": f"Diagnosis report ready for {primary_id}.",
            "data": {"primary_pattern": primary_id, "title": metadata["title"]},
        }
    )
    yield ("step", trace[-1])
    yield ("final", payload)
