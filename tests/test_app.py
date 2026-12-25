"""Streamlit UI tests with AppTest. All model calls are mocked."""

from __future__ import annotations

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import patterns, pipeline, providers, report, store

APP_FILE = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")

BITCOIN_DESCRIPTION = (
    "The FAQ does not mention Bitcoin, and the retrieved context says we only accept "
    "credit cards and PayPal. The model answer still invents Bitcoin support. No errors in the logs."
)
DEPLOY_DESCRIPTION = (
    "Right after a fresh deploy on Kubernetes, api-gateway returns 500 errors for the "
    "first few minutes. Logs show connection timeouts to vector-db. After a few minutes "
    "the errors disappear. It looks like a startup race with the dependency."
)
DIAG_JSON = {
    "primary_pattern": "P01",
    "confidence": "High",
    "severity": "High",
    "secondary_patterns": ["P06", "P01", "P07", "P99"],
    "reasoning": [
        "The FAQ does not mention Bitcoin.",
        "The answer invents a payment method not in the retrieved context.",
    ],
    "structural_fix": [
        "Require answers to use only the numbered sources.",
        "Add an abstain rule when the sources do not contain the answer.",
    ],
    "verification_steps": ["Ask about Bitcoin and confirm the system abstains."],
    "missing_information": ["The system prompt is not shown."],
}


def _fake_complete(reply: str | None = None, overrides: dict | None = None, calls: list | None = None):
    overrides = overrides or {}
    default = reply if reply is not None else json.dumps(DIAG_JSON)

    def fake_complete_chat(settings, messages, system=None, max_tokens=2048):
        if calls is not None:
            calls.append(system)
        if callable(overrides.get("reply")):
            return overrides["reply"](messages)
        if "reply" in overrides:
            return overrides["reply"]
        return default

    return fake_complete_chat


def _payload(title: str = "Bitcoin payment hallucination") -> dict:
    pattern = patterns.pattern_detail("P01")
    diagnosis = pipeline.normalize_diagnosis(DIAG_JSON)
    hints = patterns.suggest_patterns(BITCOIN_DESCRIPTION, limit=3)
    metadata = {
        "title": title,
        "description": BITCOIN_DESCRIPTION,
        "context": "",
        "created_at": "2026-12-25T10:00:00+00:00",
        "llm_provider": "OpenRouter",
        "llm_model": "openai/gpt-6.2-sol",
        "primary_id": "P01",
        "primary_name": pattern["name"],
        "confidence": "High",
        "severity": "High",
        "hints_count": len(hints),
    }
    payload = {
        "status": "ok",
        "metadata": metadata,
        "diagnosis": diagnosis,
        "pattern": pattern,
        "secondary_details": [patterns.pattern_detail("P06")],
        "local_hints": hints,
        "warnings": [],
        "trace": [
            {
                "key": "hints",
                "agent": "Pattern Matcher",
                "status": "ok",
                "summary": "Local keyword hints.",
                "data": {"hints": hints},
            },
            {
                "key": "diagnosis",
                "agent": "Diagnosis Agent",
                "status": "ok",
                "summary": "P01 · Retrieval hallucination / grounding drift · High confidence",
                "data": diagnosis,
            },
            {
                "key": "report",
                "agent": "Report Builder",
                "status": "ok",
                "summary": "Diagnosis report ready for P01.",
                "data": {"primary_pattern": "P01"},
            },
        ],
    }
    payload["report_html"] = report.build_report_html(payload)
    payload["report_markdown"] = report.build_markdown(payload)
    return payload


def _new_app(tmp_path, page: str = "home", **extra) -> AppTest:
    at = AppTest.from_file(APP_FILE, default_timeout=30)
    state = {
        "db_url": f"sqlite:///{tmp_path}/ui.sqlite",
        "workspace": "uitest",
        "page": page,
        "llm_provider": "openrouter",
        "llm_model": "openai/gpt-6.2-sol",
        "key_openrouter": "test-key",
    }
    state.update(extra)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    return at


def _all_text(at: AppTest) -> str:
    parts: list[str] = []
    for kind in ("markdown", "caption", "success", "warning", "error", "info"):
        for element in getattr(at, kind, []):
            parts.append(str(getattr(element, "value", "")))
    return " ".join(parts)


def _download_keys(at: AppTest) -> list[str]:
    keys: list[str] = []
    for element in at.get("download_button"):
        key = getattr(element, "key", None)
        if not key:
            proto = getattr(element, "proto", None)
            key = getattr(proto, "id", None) or getattr(proto, "key", None)
        keys.append(str(key or ""))
    return keys


# ---------------------------------------------------------------------------
# Landing and navigation
# ---------------------------------------------------------------------------


def test_landing_page_renders_with_how_it_works_button(tmp_path):
    at = _new_app(tmp_path)
    assert not at.exception
    labels = [button.label for button in at.button]
    assert "How it works" in labels
    assert "Get started" in labels
    text = _all_text(at)
    assert "Find the fault line" in text
    assert "Faultline" in text
    assert "12 reusable patterns" in text
    assert "Local pattern hints" in text
    assert "Minimal structural fix" in text
    assert "flow-rail six" in text
    for page_label in ("Home", "Diagnose", "Patterns", "Reports", "Settings"):
        assert page_label in labels


def test_how_it_works_dialog_opens_and_closes(tmp_path):
    at = _new_app(tmp_path)
    at.button(key="hero_how_it_works").click().run()
    assert not at.exception
    assert at.session_state["show_flow"] is True
    text = _all_text(at)
    assert "From a failure report to a structural fix" in text
    assert "Describe the failure" in text
    assert "Diagnosis Agent" in text
    assert "Report Builder" in text
    keys = [button.key for button in at.button]
    assert "dialog_get_started" in keys
    assert "dialog_close" in keys

    at.button(key="dialog_close").click().run()
    assert not at.exception
    assert at.session_state["show_flow"] is False


def test_dialog_start_a_diagnosis_goes_to_diagnose(tmp_path):
    at = _new_app(tmp_path)
    at.button(key="hero_how_it_works").click().run()
    at.button(key="dialog_get_started").click().run()
    assert not at.exception
    assert at.session_state["page"] == "diagnose"
    assert at.session_state["show_flow"] is False
    text = _all_text(at)
    assert "Describe the failure" in text
    assert "Run diagnosis" in [button.label for button in at.button]


def test_navigation_reaches_all_pages(tmp_path):
    at = _new_app(tmp_path)

    at.button(key="nav_settings").click().run()
    assert not at.exception
    assert at.session_state["page"] == "settings"
    text = _all_text(at)
    assert "Providers &amp; settings" in text or "Providers & settings" in text
    assert len(at.selectbox) >= 2

    at.button(key="nav_diagnose").click().run()
    assert not at.exception
    assert at.session_state["page"] == "diagnose"
    assert "Describe the failure" in _all_text(at)

    at.button(key="nav_patterns").click().run()
    assert not at.exception
    assert at.session_state["page"] == "patterns"
    text = _all_text(at)
    assert "Pattern library" in text
    assert "Showing 12 of 12 pattern(s)." in text

    at.button(key="nav_reports").click().run()
    assert not at.exception
    assert at.session_state["page"] == "reports"
    text = _all_text(at)
    assert "Saved diagnoses" in text
    assert "No saved diagnoses yet" in text

    at.button(key="nav_home").click().run()
    assert not at.exception
    assert at.session_state["page"] == "home"
    assert "Find the fault line" in _all_text(at)


# ---------------------------------------------------------------------------
# Pattern library page
# ---------------------------------------------------------------------------


def test_patterns_page_lists_all_patterns(tmp_path):
    at = _new_app(tmp_path, page="patterns")
    assert not at.exception
    text = _all_text(at)
    assert "Showing 12 of 12 pattern(s)." in text
    labels = [expander.label for expander in at.expander]
    assert len(labels) == 12
    assert "P01 · Retrieval hallucination / grounding drift" in labels
    assert "P10 · Startup ordering / dependency not ready" in labels
    assert "P12 · Multi-tenant or multi-agent interference" in labels


def test_patterns_page_search_filters_and_empty_state(tmp_path):
    at = _new_app(tmp_path, page="patterns")
    at.text_input(key="pattern_search").set_value("secret").run()
    assert not at.exception
    text = _all_text(at)
    assert "Showing 1 of 12 pattern(s)." in text
    labels = [expander.label for expander in at.expander]
    assert labels == ["P11 · Config or secrets drift across environments"]

    at.text_input(key="pattern_search").set_value("zzzz-no-match").run()
    assert not at.exception
    text = _all_text(at)
    assert "Showing 0 of 12 pattern(s)." in text
    assert "No matching patterns" in text
    assert at.expander == []

    at.text_input(key="pattern_search").set_value("tenant").run()
    assert not at.exception
    labels = [expander.label for expander in at.expander]
    assert any(label.startswith("P12") for label in labels)

    at.text_input(key="pattern_search").set_value("").run()
    assert len(at.expander) == 12


def test_patterns_page_expander_shows_details(tmp_path):
    at = _new_app(tmp_path, page="patterns")
    text = _all_text(at)
    assert "Symptoms" in text
    assert "Likely causes" in text
    assert "Structural fixes" in text
    assert "Diagnostic checks" in text
    assert "Matcher keywords" in text


# ---------------------------------------------------------------------------
# Settings page
# ---------------------------------------------------------------------------


def test_settings_shows_ready_and_one_key_field(tmp_path):
    at = _new_app(tmp_path, page="settings")
    assert not at.exception
    labels = [box.label for box in at.text_input]
    assert labels.count("OpenRouter API key") == 1
    text = _all_text(at)
    assert "Ready. Diagnosis model: OpenRouter" in text


def test_settings_warns_when_key_is_missing(tmp_path):
    at = _new_app(tmp_path, page="settings", key_openrouter="")
    assert not at.exception
    text = _all_text(at)
    assert "Some settings are still missing" in text
    assert "API key for OpenRouter" in text


def test_switching_providers_updates_model_fields_and_captions(tmp_path):
    at = _new_app(tmp_path, page="settings", key_anthropic="ant-key", key_google="google-key")
    at.selectbox(key="llm_provider").set_value("anthropic").run()
    assert not at.exception
    assert at.session_state["llm_model"] == "claude-sonnet-5-6"
    labels = [box.label for box in at.text_input]
    assert "Anthropic (Claude) API key" in labels
    assert "OpenRouter API key" not in labels
    assert "Ready. Diagnosis model: Anthropic (Claude)" in _all_text(at)

    at.selectbox(key="llm_provider").set_value("custom").run()
    assert not at.exception
    labels = [box.label for box in at.text_input]
    assert "Base URL" in labels
    assert "Model" in labels
    assert "API key" not in " ".join(labels)
    assert "No API key is needed for the current provider" in _all_text(at)

    at.selectbox(key="llm_provider").set_value("ollama").run()
    assert not at.exception
    labels = [box.label for box in at.text_input]
    assert "Base URL" in labels
    assert "No API key is needed for the current provider" in _all_text(at)
    assert "API key is optional for this provider." in _all_text(at)

    at.selectbox(key="llm_provider").set_value("google").run()
    assert not at.exception
    assert at.session_state["llm_model"] == "gemini-3.8-flash"
    assert "Google Gemini API key" in [box.label for box in at.text_input]


def test_settings_connection_buttons_and_model_loading(monkeypatch, tmp_path):
    at = _new_app(tmp_path, page="settings")
    assert not at.exception

    monkeypatch.setattr(
        providers,
        "complete_chat",
        lambda settings, messages, system=None, max_tokens=2048: "OK",
    )
    at.button(key="llm_test").click().run()
    assert not at.exception
    assert any("Connected. Model replied: OK" in item.value for item in at.success)

    monkeypatch.setattr(providers, "fetch_models", lambda settings: ["model-a", "model-b"])
    at.button(key="llm_fetch").click().run()
    assert not at.exception
    assert at.session_state["fetched_models"]["llm:openrouter"] == ["model-a", "model-b"]
    assert any("Loaded 2 models for OpenRouter." in item.value for item in at.success)

    at.button(key="db_test").click().run()
    assert not at.exception
    assert any(
        "Connected. 0 saved diagnosis record(s) in workspace 'uitest'." in item.value
        for item in at.success
    )


def test_settings_shows_provider_errors(monkeypatch, tmp_path):
    at = _new_app(tmp_path, page="settings")
    monkeypatch.setattr(
        providers,
        "complete_chat",
        lambda settings, messages, system=None, max_tokens=2048: (_ for _ in ()).throw(
            providers.ProviderError("Provider rejected the key.")
        ),
    )
    at.button(key="llm_test").click().run()
    assert not at.exception
    assert any("Provider rejected the key." in item.value for item in at.error)

    monkeypatch.setattr(
        providers,
        "fetch_models",
        lambda settings: (_ for _ in ()).throw(providers.ProviderError("Model list failed.")),
    )
    at.button(key="llm_fetch").click().run()
    assert not at.exception
    assert any("Model list failed." in item.value for item in at.error)


# ---------------------------------------------------------------------------
# Diagnose page
# ---------------------------------------------------------------------------


def test_diagnose_empty_input_shows_error(tmp_path):
    at = _new_app(tmp_path, page="diagnose")
    assert not at.exception
    at.button(key="diagnose_run").click().run()
    assert not at.exception
    assert any(
        "Describe the failure before you run the diagnosis." in item.value for item in at.error
    )
    assert at.session_state["last_diagnosis"] is None
    assert store.count_diagnoses(store.get_engine(f"sqlite:///{tmp_path}/ui.sqlite"), "uitest") == 0


def test_diagnose_examples_fill_form(tmp_path):
    at = _new_app(tmp_path, page="diagnose")
    at.button(key="example_bitcoin").click().run()
    assert not at.exception
    assert at.session_state["failure_label"] == "Bitcoin payment hallucination"
    assert "Bitcoin" in at.session_state["failure_description"]
    assert "invents Bitcoin" in at.text_area(key="failure_description").value
    assert at.session_state["failure_context"] == ""

    at.button(key="example_deploy").click().run()
    assert not at.exception
    assert at.session_state["failure_label"] == "Deploy 500s for first minutes"
    assert "connection timeouts" in at.session_state["failure_description"]

    at.button(key="example_secret").click().run()
    assert not at.exception
    assert at.session_state["failure_label"] == "Missing secret in production"
    assert "SECRET_RAG_KEY" in at.session_state["failure_description"]


def test_diagnose_full_run_saves_report_and_reports_flow(monkeypatch, tmp_path):
    calls: list = []
    monkeypatch.setattr(providers, "complete_chat", _fake_complete(calls=calls))
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"

    at = _new_app(tmp_path, page="diagnose")
    assert not at.exception
    at.text_area(key="failure_description").set_value(BITCOIN_DESCRIPTION).run()
    at.text_area(key="failure_context").set_value("Logs: no errors.").run()
    at.text_input(key="failure_label").set_value("Bitcoin incident").run()
    at.button(key="diagnose_run").click().run()
    assert not at.exception

    last = at.session_state["last_diagnosis"]
    assert last is not None and last["status"] == "ok"
    saved_id = last["saved_id"]
    assert saved_id is not None
    assert last["metadata"]["title"] == "Bitcoin incident"
    assert last["metadata"]["primary_id"] == "P01"
    assert last["metadata"]["context"] == "Logs: no errors."
    assert last["warnings"] == []
    assert len(calls) == 1
    assert at.session_state["diagnosis_error"] is None

    engine = store.get_engine(db_url)
    assert store.count_diagnoses(engine, "uitest") == 1
    rows = store.list_diagnoses(engine, "uitest")
    assert rows[0]["id"] == saved_id
    assert rows[0]["title"] == "Bitcoin incident"
    assert rows[0]["primary_pattern_id"] == "P01"

    text = _all_text(at)
    assert "Diagnosis at a glance" in text
    assert "P01" in text
    assert "Minimal structural fix" in text
    assert "Local keyword hints" in text
    assert "Saved to Reports as diagnosis #" in text
    expander_labels = [expander.label for expander in at.expander]
    assert "Pattern Matcher · complete" in expander_labels
    assert "Diagnosis Agent · complete" in expander_labels
    assert "Report Builder · complete" in expander_labels
    assert any("primary_pattern" in code.value for code in at.code)
    download_keys = _download_keys(at)
    assert "last_download_report" in download_keys
    assert "last_download_markdown" in download_keys
    assert "last_download_json" in download_keys

    # Open Reports from the saved notice.
    at.button(key="diagnose_open_reports").click().run()
    assert not at.exception
    assert at.session_state["page"] == "reports"
    text = _all_text(at)
    assert "Saved diagnoses" in text
    assert "Bitcoin incident" in text
    assert "P01" in text
    assert "Severity: High" in text

    # Open the saved diagnosis.
    at.button(key=f"open_report_{saved_id}").click().run()
    assert not at.exception
    assert at.session_state["open_report_id"] == saved_id
    text = _all_text(at)
    assert "Saved diagnosis" in text
    assert "Diagnosis at a glance" in text
    assert "Primary pattern" in text
    assert "Pattern Matcher · complete" in [expander.label for expander in at.expander]
    saved_downloads = _download_keys(at)
    assert "saved_download_report" in saved_downloads
    assert "saved_download_markdown" in saved_downloads
    assert "saved_download_json" in saved_downloads

    # Back to the list, then delete.
    at.button(key="report_back").click().run()
    assert not at.exception
    assert at.session_state["open_report_id"] is None
    assert at.button(key=f"delete_report_{saved_id}") is not None

    at.button(key=f"delete_report_{saved_id}").click().run()
    assert not at.exception
    assert store.count_diagnoses(engine, "uitest") == 0
    assert any("Diagnosis deleted." in item.value for item in at.success)
    assert "No saved diagnoses yet" in _all_text(at)

    at.button(key="reports_empty_run").click().run()
    assert not at.exception
    assert at.session_state["page"] == "diagnose"


def test_diagnose_recovers_from_first_invalid_json(monkeypatch, tmp_path):
    calls: list = []

    def reply(messages):
        if len(calls) == 1:
            return "not json"
        return json.dumps(DIAG_JSON)

    monkeypatch.setattr(providers, "complete_chat", _fake_complete(overrides={"reply": reply}, calls=calls))
    at = _new_app(tmp_path, page="diagnose", failure_description=BITCOIN_DESCRIPTION)
    at.button(key="diagnose_run").click().run()
    assert not at.exception
    last = at.session_state["last_diagnosis"]
    assert last is not None and last["status"] == "ok"
    assert last["saved_id"] is not None
    assert len(calls) == 2
    assert at.session_state["diagnosis_error"] is None


def test_diagnose_invalid_json_failure_saves_nothing(monkeypatch, tmp_path):
    calls: list = []
    monkeypatch.setattr(
        providers,
        "complete_chat",
        _fake_complete(reply="not json", calls=calls),
    )
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"
    at = _new_app(tmp_path, page="diagnose", failure_description=BITCOIN_DESCRIPTION)
    at.button(key="diagnose_run").click().run()
    assert not at.exception
    error = at.session_state["diagnosis_error"]
    assert error and "could not be completed" in error
    assert at.session_state["last_diagnosis"] is None
    assert len(calls) == 2
    assert store.count_diagnoses(store.get_engine(db_url), "uitest") == 0
    assert any("could not be completed" in item.value for item in at.error)


def test_diagnose_provider_error_saves_nothing(monkeypatch, tmp_path):
    def fail(settings, messages, system=None, max_tokens=2048):
        raise providers.ProviderError("Provider rejected the key.")

    monkeypatch.setattr(providers, "complete_chat", fail)
    at = _new_app(tmp_path, page="diagnose", failure_description=BITCOIN_DESCRIPTION)
    at.button(key="diagnose_run").click().run()
    assert not at.exception
    assert "Provider rejected the key." in at.session_state["diagnosis_error"]
    assert at.session_state["last_diagnosis"] is None
    assert any("Provider rejected the key." in item.value for item in at.error)


def test_diagnose_hint_mismatch_shows_review_note(monkeypatch, tmp_path):
    monkeypatch.setattr(
        providers,
        "complete_chat",
        _fake_complete(reply=json.dumps(DIAG_JSON)),
    )
    at = _new_app(
        tmp_path,
        page="diagnose",
        failure_description=DEPLOY_DESCRIPTION,
        failure_label="Deploy race",
    )
    at.button(key="diagnose_run").click().run()
    assert not at.exception
    last = at.session_state["last_diagnosis"]
    assert last is not None and last["status"] == "ok"
    assert last["local_hints"][0]["id"] == "P10"
    assert any("Local keyword hints point to P10" in item for item in last["warnings"])
    text = _all_text(at)
    assert "Notes from this run" in text
    assert "Local keyword hints point to P10" in text


# ---------------------------------------------------------------------------
# Reports page with seeded data
# ---------------------------------------------------------------------------


def test_reports_lists_only_current_workspace(tmp_path):
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"
    engine = store.get_engine(db_url)
    store.save_diagnosis(engine, "other", _payload("Other clinic case"))
    at = _new_app(tmp_path, page="reports")
    assert not at.exception
    text = _all_text(at)
    assert "No saved diagnoses yet" in text
    assert "Other clinic case" not in text

    saved_id = store.save_diagnosis(engine, "uitest", _payload("Bitcoin incident"))
    at.run()
    assert not at.exception
    text = _all_text(at)
    assert "Bitcoin incident" in text
    assert "Other clinic case" not in text
    assert at.button(key=f"open_report_{saved_id}") is not None


def test_reports_open_seeded_report_review_and_downloads(tmp_path):
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"
    engine = store.get_engine(db_url)
    saved_id = store.save_diagnosis(engine, "uitest", _payload("Bitcoin incident"))
    at = _new_app(tmp_path, page="reports", open_report_id=saved_id)
    assert not at.exception
    text = _all_text(at)
    assert "Saved diagnosis" in text
    assert "Bitcoin incident" in text
    assert "Diagnosis at a glance" in text
    assert "Primary pattern" in text
    assert "Minimal structural fix" in text
    assert "Retrieval hallucination" in text
    expander_labels = [expander.label for expander in at.expander]
    assert "Pattern Matcher · complete" in expander_labels
    assert "Diagnosis Agent · complete" in expander_labels
    assert "Report Builder · complete" in expander_labels
    download_keys = _download_keys(at)
    assert "saved_download_report" in download_keys
    assert "saved_download_markdown" in download_keys
    assert "saved_download_json" in download_keys
    assert at.button(key="report_back") is not None


def test_reports_missing_report_id_shows_warning(tmp_path):
    at = _new_app(tmp_path, page="reports", open_report_id=999)
    assert not at.exception
    assert at.session_state["open_report_id"] is None
    assert any("That diagnosis was not found" in item.value for item in at.warning)


def test_reports_open_delete_flow_with_flash(tmp_path):
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"
    engine = store.get_engine(db_url)
    keep_id = store.save_diagnosis(engine, "uitest", _payload("Keep this case"))
    drop_id = store.save_diagnosis(engine, "uitest", _payload("Drop this case"))
    at = _new_app(tmp_path, page="reports")
    assert not at.exception
    at.button(key=f"open_report_{drop_id}").click().run()
    assert at.session_state["open_report_id"] == drop_id
    at.button(key="report_back").click().run()
    assert at.session_state["open_report_id"] is None
    at.button(key=f"delete_report_{drop_id}").click().run()
    assert not at.exception
    assert store.count_diagnoses(engine, "uitest") == 1
    assert [row["id"] for row in store.list_diagnoses(engine, "uitest")] == [keep_id]
    assert any("Diagnosis deleted." in item.value for item in at.success)
    text = _all_text(at)
    assert "Keep this case" in text
    assert "Drop this case" not in text


def test_reports_database_error_is_shown(tmp_path):
    at = _new_app(tmp_path, page="reports", db_url="not-a-valid-url")
    assert not at.exception
    assert any("Could not open the diagnosis library" in item.value for item in at.error)
