"""Diagnose page: failure input, examples, live progress and the diagnosis."""

from __future__ import annotations

import streamlit as st

from app import pipeline, store
from .common import (
    build_settings,
    esc,
    go,
    render_page_head,
)
from .result_view import render_result

EXAMPLES: list[dict[str, str]] = [
    {
        "key": "bitcoin",
        "label": "Bitcoin payment hallucination",
        "title": "Bitcoin payment hallucination",
        "description": (
            "We have a RAG chatbot that answers questions from a product FAQ. "
            "The FAQ only covers billing rules for our SaaS product and does not mention cryptocurrency.\n\n"
            "User question: \"Can I pay my subscription with Bitcoin?\"\n\n"
            "Retrieved context:\n"
            "- \"We only accept major credit cards and PayPal.\"\n"
            "- \"All payments are processed in USD.\"\n\n"
            "Model answer: \"Yes, you can pay with Bitcoin. We support several cryptocurrencies "
            "through a third-party payment gateway.\"\n\n"
            "Logs: no errors. Retrieval shows the FAQ chunks above, but the model still "
            "confidently invents Bitcoin support."
        ),
    },
    {
        "key": "deploy",
        "label": "Deploy 500s for first minutes",
        "title": "Deploy 500s for first minutes",
        "description": (
            "We have a RAG API with three services: api-gateway, rag-worker, and vector-db. "
            "In local docker compose everything works.\n\n"
            "In production the services run on Kubernetes. Right after a fresh deploy, "
            "api-gateway returns 500 errors for the first few minutes. Logs show connection "
            "timeouts from api-gateway to vector-db.\n\n"
            "After a few minutes the errors disappear and the system behaves normally. "
            "We suspect a startup race between api-gateway and vector-db but are not sure "
            "how to fix it properly."
        ),
    },
    {
        "key": "secret",
        "label": "Missing secret in production",
        "title": "Missing secret in production",
        "description": (
            "We added a new environment variable SECRET_RAG_KEY for middleware that signs "
            "outgoing requests to an internal search API.\n\n"
            "On developer machines SECRET_RAG_KEY is defined in .env and everything works.\n\n"
            "We deployed a new version to production but forgot to add SECRET_RAG_KEY. "
            "The first requests fail with 500 errors and \"missing secret\" messages in the logs.\n\n"
            "After hot-patching the secret into production the errors stop. However, similar "
            "\"first deploy breaks because of missing config\" incidents keep happening."
        ),
    },
]


def _load_example(description: str, label: str) -> None:
    st.session_state["failure_description"] = description
    st.session_state["failure_context"] = ""
    st.session_state["failure_label"] = label


def _run_diagnosis(description: str, context: str, label: str) -> None:
    settings = build_settings()
    final: dict | None = None
    with st.status("Opening the clinic…", expanded=True) as status:
        try:
            for kind, payload in pipeline.run_diagnosis(settings, description, context, label):
                if kind == "status":
                    status.update(label=str(payload))
                elif kind == "step":
                    entry = payload if isinstance(payload, dict) else {}
                    ok = entry.get("status") == "ok"
                    mark = "✓" if ok else "✗"
                    st.write(f"{mark} {entry.get('agent', 'Agent')}: {entry.get('summary', '')}")
                elif kind == "final":
                    final = payload if isinstance(payload, dict) else None
        except Exception as exc:  # noqa: BLE001
            final = {"status": "error", "error": f"Unexpected error: {exc}"}

        if not final:
            final = {"status": "error", "error": "The diagnosis ended without a result."}

        if final.get("status") != "ok":
            status.update(label="Diagnosis failed", state="error", expanded=True)
            st.session_state["diagnosis_error"] = str(
                final.get("error") or "The diagnosis failed."
            )
            st.session_state["last_diagnosis"] = None
            return

        saved_id: int | None = None
        save_error: str | None = None
        try:
            engine = store.get_engine(settings.db_url)
            saved_id = store.save_diagnosis(engine, settings.workspace, final)
        except Exception as exc:  # noqa: BLE001
            save_error = str(exc)
            status.update(
                label="Report ready, but it could not be saved to the library.",
                state="error",
                expanded=False,
            )
        if save_error is None:
            primary = final.get("metadata", {}).get("primary_id", "")
            status.update(
                label=f"Diagnosis ready for {primary}. Saved to Reports.",
                state="complete",
                expanded=False,
            )
        final["saved_id"] = saved_id
        st.session_state["diagnosis_error"] = (
            f"Report ready, but it could not be saved: {save_error}" if save_error else None
        )
        st.session_state["last_diagnosis"] = final


def render_diagnose() -> None:
    render_page_head(
        "Diagnose",
        "Describe the failure",
        "Write what went wrong in plain words. Add logs, a prompt or an example answer if you have them. Faultline matches the case to a pattern and proposes a minimal structural fix.",
    )
    settings = build_settings()
    problems = settings.missing_settings()
    if problems:
        st.warning(
            "Before you run a diagnosis: "
            + " ".join(problems)
            + " Open Settings to add a provider key or choose another provider."
        )
        if st.button("Open Settings", key="diagnose_open_settings"):
            go("settings")
    else:
        st.caption(
            f"Diagnosis model: {settings.provider_label()} · {settings.effective_model()}"
        )

    with st.container(border=True):
        st.text_area(
            "What went wrong?",
            key="failure_description",
            height=190,
            placeholder=(
                "Example: The answer contradicts the retrieved documents. "
                "Include what the system should have done and what it did instead."
            ),
            help="Required. More detail gives a firmer diagnosis.",
        )
        st.text_area(
            "Logs, prompt or example output (optional)",
            key="failure_context",
            height=110,
            placeholder="Paste the prompt, retrieved context, logs or the bad answer here.",
        )
        st.text_input(
            "Short label (optional)",
            key="failure_label",
            placeholder="e.g. Bitcoin payment hallucination",
            help="Used as the report title and in the Reports list.",
        )
        st.caption("Try an example:")
        example_cols = st.columns(len(EXAMPLES))
        for col, example in zip(example_cols, EXAMPLES):
            with col:
                st.button(
                    example["label"],
                    key=f"example_{example['key']}",
                    width="stretch",
                    on_click=_load_example,
                    args=(example["description"], example["title"]),
                )
        run_clicked = st.button(
            "Run diagnosis",
            key="diagnose_run",
            type="primary",
            width="stretch",
            disabled=bool(problems),
        )

    if run_clicked:
        description = str(st.session_state.get("failure_description") or "").strip()
        context = str(st.session_state.get("failure_context") or "").strip()
        label = str(st.session_state.get("failure_label") or "").strip()
        st.session_state["diagnosis_error"] = None
        st.session_state["open_report_id"] = None
        _run_diagnosis(description, context, label)

    error = st.session_state.get("diagnosis_error")
    if error:
        st.error(str(error))

    last = st.session_state.get("last_diagnosis")
    if isinstance(last, dict) and last.get("status") == "ok":
        saved_id = last.get("saved_id")
        current = build_settings()
        if saved_id:
            col_note, col_btn = st.columns([4, 1.4], vertical_alignment="center")
            with col_note:
                st.markdown(
                    f'<div class="saved-note">Saved to Reports as diagnosis #{int(saved_id)} · '
                    f"workspace <strong>{esc(current.workspace)}</strong></div>",
                    unsafe_allow_html=True,
                )
            with col_btn:
                if st.button("Open Reports", key="diagnose_open_reports", width="stretch"):
                    go("reports")
        render_result(last, key_prefix="last")
