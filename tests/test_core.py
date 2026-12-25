"""Core tests: patterns, settings, providers, pipeline, reports and storage.

All network calls are mocked. No API key or internet access is needed.
"""

from __future__ import annotations

import json
import sys
import types

import pytest

from app import patterns, pipeline, providers, report, store
from app.settings import (
    LLM_PROVIDERS,
    Settings,
    default_workspace,
    env_key_for,
    load_default_keys,
    read_secret,
)

BITCOIN_DESCRIPTION = (
    "The FAQ does not mention Bitcoin, and the retrieved context says we only accept "
    "credit cards and PayPal. The model answer still invents Bitcoin support. No errors in the logs."
)
DEPLOY_DESCRIPTION = (
    "Right after a fresh deploy on Kubernetes, api-gateway returns 500 errors for the "
    "first few minutes. Logs show connection timeouts to vector-db. After a few minutes "
    "the errors disappear. It looks like a startup race with the dependency."
)
SECRET_DESCRIPTION = (
    "We added a new environment variable SECRET_RAG_KEY. It works on my machine in .env. "
    "In production the first requests fail with missing secret errors after deploy."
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


def _settings(**overrides) -> Settings:
    values = {
        "llm_provider": "openrouter",
        "llm_key": "test-key",
        "llm_model": "openai/gpt-6.2-sol",
        "db_url": "sqlite:///:memory:",
        "workspace": "testws",
    }
    values.update(overrides)
    return Settings(**values)


def _sample_payload(title: str = "Bitcoin payment hallucination") -> dict:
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


def _run(settings: Settings, **kwargs) -> tuple[list[tuple[str, object]], dict]:
    params = {"description": BITCOIN_DESCRIPTION, "context": "", "label": "Bitcoin payment hallucination"}
    params.update(kwargs)
    events = list(pipeline.run_diagnosis(settings, **params))
    finals = [payload for kind, payload in events if kind == "final"]
    assert len(finals) == 1
    return events, finals[0]


# ---------------------------------------------------------------------------
# Pattern library
# ---------------------------------------------------------------------------


def test_pattern_catalogue_is_complete():
    assert list(patterns.PATTERN_IDS) == [f"P{index:02d}" for index in range(1, 13)]
    assert len(patterns.PATTERNS) == 12
    for pattern in patterns.PATTERNS:
        assert pattern["id"] in patterns.PATTERN_LOOKUP
        assert pattern["name"]
        assert pattern["summary"]
        for field in ("symptoms", "causes", "fixes", "checks", "keywords"):
            assert pattern[field], f"{pattern['id']} needs {field}"
        assert all(isinstance(item, str) and item.strip() for item in pattern["symptoms"])
    context = patterns.pattern_context()
    for pattern in patterns.PATTERNS:
        assert f"{pattern['id']}: {pattern['name']}" in context
    assert patterns.pattern_detail("P01")["name"] == "Retrieval hallucination / grounding drift"
    assert patterns.pattern_detail("P99") is None
    assert patterns.pattern_detail("") is None


def test_resolve_pattern_id_variants():
    assert patterns.resolve_pattern_id("P01") == "P01"
    assert patterns.resolve_pattern_id("p1") == "P01"
    assert patterns.resolve_pattern_id("1") == "P01"
    assert patterns.resolve_pattern_id("P10") == "P10"
    assert patterns.resolve_pattern_id("12") == "P12"
    assert patterns.resolve_pattern_id(" P03 ") == "P03"
    assert patterns.resolve_pattern_id("Embedding mismatch") == "P03"
    assert patterns.resolve_pattern_id("Startup ordering") == "P10"
    assert patterns.resolve_pattern_id("P99") == ""
    assert patterns.resolve_pattern_id("P00") == ""
    assert patterns.resolve_pattern_id("not a pattern") == ""
    assert patterns.resolve_pattern_id("") == ""
    assert patterns.resolve_pattern_id(None) == ""


def test_suggest_patterns_keyword_hints():
    bitcoin = patterns.suggest_patterns(BITCOIN_DESCRIPTION)
    assert bitcoin[0]["id"] == "P01"
    assert "bitcoin" in bitcoin[0]["matched"]
    assert bitcoin[0]["score"] >= 2

    deploy = patterns.suggest_patterns(DEPLOY_DESCRIPTION)
    assert deploy[0]["id"] == "P10"
    assert any("500 errors" in term or "first few minutes" in term for term in deploy[0]["matched"])

    secret = patterns.suggest_patterns(SECRET_DESCRIPTION)
    assert secret[0]["id"] == "P11"

    chunk = patterns.suggest_patterns("The chunks are split mid-sentence and truncated at the boundary.")
    assert chunk[0]["id"] == "P02"

    tenants = patterns.suggest_patterns("Two tenants overwrite shared state and cause cross-tenant leakage.")
    assert tenants[0]["id"] == "P12"

    assert patterns.suggest_patterns("") == []
    assert patterns.suggest_patterns("   ") == []
    assert patterns.suggest_patterns("hello world, nothing to see here") == []
    assert len(patterns.suggest_patterns(BITCOIN_DESCRIPTION, limit=1)) == 1


def test_clean_pattern_list_rules():
    assert patterns.clean_pattern_list(["P06", "P06", "P01", "bad", "P02"], exclude="P01") == [
        "P06",
        "P02",
    ]
    assert patterns.clean_pattern_list(["P06", "P07", "P08"], exclude="P01") == ["P06", "P07"]
    assert patterns.clean_pattern_list("p3") == ["P03"]
    assert patterns.clean_pattern_list([{"id": "P05"}, {"pattern": "P04"}]) == ["P05", "P04"]
    assert patterns.clean_pattern_list(None) == []
    assert patterns.clean_pattern_list(123) == []


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


def test_settings_defaults_and_missing_key():
    settings = Settings()
    assert settings.provider_id() == "openrouter"
    assert settings.effective_model() == LLM_PROVIDERS["openrouter"]["default_model"]
    problems = Settings().missing_settings()
    assert len(problems) == 1
    assert "OpenRouter" in problems[0]

    ready = Settings(llm_key="k")
    assert ready.missing_settings() == []
    assert ready.is_ready()


def test_provider_presets_are_well_formed():
    for provider_id, preset in LLM_PROVIDERS.items():
        assert preset["label"], provider_id
        assert preset["compat"] in ("openai", "anthropic")
        if provider_id != "custom":
            assert preset["base_url"] or preset["compat"] == "anthropic", provider_id
            assert preset["default_model"], provider_id


def test_provider_specific_requirements():
    anthropic = Settings(llm_provider="anthropic", llm_key="k")
    assert anthropic.provider_label() == "Anthropic (Claude)"
    assert anthropic.effective_base_url() == ""
    assert anthropic.missing_settings() == []

    google = Settings(llm_provider="google", llm_key="k")
    assert google.effective_base_url() == "https://generativelanguage.googleapis.com/v1beta/openai/"
    assert google.effective_model() == "gemini-3.8-flash"
    assert google.missing_settings() == []

    custom = Settings(llm_provider="custom")
    problems = custom.missing_settings()
    assert any("base URL" in problem for problem in problems)
    assert not any("API key" in problem for problem in problems)
    assert custom.effective_model() == ""
    assert Settings(llm_provider="custom", llm_base_url="https://x.example/v1", llm_model="m").missing_settings() == []

    ollama = Settings(llm_provider="ollama")
    assert ollama.missing_settings() == []
    assert ollama.effective_base_url() == "http://localhost:11434/v1"

    bogus = Settings(llm_provider="bogus", llm_key="k")
    assert bogus.provider_id() == "openrouter"
    assert bogus.provider_label() == "OpenRouter"


def test_env_and_secret_loading(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "env-openrouter")
    monkeypatch.setenv("OPENAI_API_KEY", "env-openai")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "env-gemini")
    monkeypatch.setenv("FAULTLINE_WORKSPACE", "clinic-a")
    assert read_secret("OPENAI_API_KEY") == "env-openai"
    assert read_secret("MISSING_KEY_XYZ") == ""
    assert env_key_for("google") == "env-gemini"
    keys = load_default_keys()
    assert keys["openrouter"] == "env-openrouter"
    assert keys["openai"] == "env-openai"
    assert keys["google"] == "env-gemini"
    assert default_workspace() == "clinic-a"

    monkeypatch.delenv("FAULTLINE_WORKSPACE", raising=False)
    monkeypatch.setenv("DIAG_WORKSPACE", "clinic-b")
    assert default_workspace() == "clinic-b"


# ---------------------------------------------------------------------------
# Providers
# ---------------------------------------------------------------------------


def test_complete_chat_dispatches_to_openai_compatible(monkeypatch):
    captured = {}

    def fake_stream(provider_id, label, api_key, base_url, model, messages, system, max_tokens):
        captured.update(
            provider_id=provider_id,
            label=label,
            api_key=api_key,
            base_url=base_url,
            model=model,
            system=system,
            max_tokens=max_tokens,
        )
        yield "done"

    monkeypatch.setattr(providers, "_stream_openai_compatible", fake_stream)
    settings = _settings(llm_provider="google", llm_key="google-key", llm_model="")
    text = providers.complete_chat(
        settings,
        [{"role": "user", "content": "Hi"}],
        system="System prompt",
        max_tokens=123,
    )
    assert text == "done"
    assert captured["provider_id"] == "google"
    assert captured["base_url"] == "https://generativelanguage.googleapis.com/v1beta/openai/"
    assert captured["model"] == "gemini-3.8-flash"
    assert captured["system"] == "System prompt"
    assert captured["max_tokens"] == 123
    assert captured["api_key"] == "google-key"


def test_missing_key_and_empty_model_raise():
    with pytest.raises(providers.ProviderError, match="API key"):
        list(providers.stream_chat(_settings(llm_provider="anthropic", llm_key=""), [{"role": "user", "content": "Hi"}]))
    with pytest.raises(providers.ProviderError, match="model"):
        list(providers.stream_chat(_settings(llm_provider="custom", llm_model="", llm_base_url="https://x.example/v1"), [{"role": "user", "content": "Hi"}]))
    with pytest.raises(providers.ProviderError, match="base URL"):
        list(
            providers._stream_openai_compatible(
                "custom", "Custom", "", "", "m", [{"role": "user", "content": "Hi"}], None, 10
            )
        )


def test_clean_messages_merges_and_drops_invalid_turns():
    cleaned = providers._clean_messages(
        [
            {"role": "assistant", "content": "Leading assistant should go"},
            {"role": "user", "content": "First"},
            {"role": "user", "content": "Second"},
            {"role": "tool", "content": "ignored"},
            {"role": "assistant", "content": " Reply "},
        ]
    )
    assert cleaned == [
        {"role": "user", "content": "First\n\nSecond"},
        {"role": "assistant", "content": "Reply"},
    ]
    assert providers._clean_messages([{"role": "assistant", "content": "only"}]) == []


def test_openai_compatible_stream_uses_openrouter_headers(monkeypatch):
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["create"] = kwargs
            return [
                types.SimpleNamespace(
                    choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="Hel"))]
                ),
                types.SimpleNamespace(choices=[]),
                types.SimpleNamespace(
                    choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="lo"))]
                ),
            ]

    class FakeClient:
        def __init__(self):
            self.chat = types.SimpleNamespace(completions=FakeCompletions())

    def fake_openai(**kwargs):
        captured["client"] = kwargs
        return FakeClient()

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=fake_openai))
    chunks = list(
        providers._stream_openai_compatible(
            "openrouter",
            "OpenRouter",
            "test-key",
            "https://openrouter.ai/api/v1",
            "openai/gpt-6.2-sol",
            [{"role": "user", "content": "Hi"}],
            "System prompt",
            256,
        )
    )
    assert chunks == ["Hel", "lo"]
    assert captured["client"]["api_key"] == "test-key"
    assert captured["client"]["base_url"] == "https://openrouter.ai/api/v1"
    assert captured["client"]["default_headers"]["X-Title"] == "Faultline · RAG Failure Clinic"
    assert "rag-failure-diagnostics-clinic" in captured["client"]["default_headers"]["HTTP-Referer"]
    assert captured["create"]["model"] == "openai/gpt-6.2-sol"
    assert captured["create"]["stream"] is True
    assert captured["create"]["messages"][0] == {"role": "system", "content": "System prompt"}
    assert captured["create"]["messages"][1] == {"role": "user", "content": "Hi"}


def test_openai_compatible_wraps_errors(monkeypatch):
    class FakeCompletions:
        def create(self, **kwargs):
            raise RuntimeError("boom")

    class FakeClient:
        def __init__(self):
            self.chat = types.SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=lambda **kwargs: FakeClient()))
    with pytest.raises(providers.ProviderError, match="OpenRouter request failed: boom"):
        list(
            providers._stream_openai_compatible(
                "openrouter", "OpenRouter", "k", "https://openrouter.ai/api/v1",
                "m", [{"role": "user", "content": "Hi"}], None, 10,
            )
        )


def test_anthropic_stream_without_temperature(monkeypatch):
    captured = {}

    class FakeStream:
        def __init__(self, kwargs):
            captured["stream"] = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        @property
        def text_stream(self):
            yield "Hel"
            yield "lo"

    class FakeClient:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.messages = types.SimpleNamespace(
                stream=lambda **stream_kwargs: FakeStream(stream_kwargs)
            )

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeClient))
    settings = _settings(llm_provider="anthropic", llm_key="ant-key", llm_model="claude-sonnet-5-6")
    chunks = list(
        providers.stream_chat(
            settings,
            [{"role": "user", "content": "Hi"}],
            system="System prompt",
            max_tokens=64,
        )
    )
    assert chunks == ["Hel", "lo"]
    assert captured["client"]["api_key"] == "ant-key"
    assert captured["stream"]["model"] == "claude-sonnet-5-6"
    assert captured["stream"]["system"] == "System prompt"
    assert captured["stream"]["max_tokens"] == 64
    assert "temperature" not in captured["stream"]


def test_fetch_models_filters_and_normalizes(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 200
        reason = "OK"
        text = ""

        def json(self):
            return {
                "data": [
                    {"id": "models/gemini-3.8-flash"},
                    {"id": "text-embedding-004"},
                    {"id": "models/gemini-4-neon"},
                ]
            }

    def fake_get(url, headers=None, timeout=20):
        captured.update(url=url, headers=headers)
        return FakeResponse()

    monkeypatch.setattr(providers.requests, "get", fake_get)
    settings = _settings(llm_provider="google", llm_key="google-key", llm_model="")
    models = providers.fetch_models(settings)
    assert models == ["gemini-3.8-flash", "gemini-4-neon"]
    assert captured["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/models"
    assert captured["headers"]["Authorization"] == "Bearer google-key"

    with pytest.raises(providers.ProviderError, match="API key"):
        providers.fetch_models(_settings(llm_provider="openai", llm_key=""))
    with pytest.raises(providers.ProviderError, match="base URL"):
        providers.fetch_models(_settings(llm_provider="custom", llm_base_url="", llm_model="m"))

    class ErrorResponse:
        status_code = 401
        reason = "Unauthorized"
        text = ""

        def json(self):
            return {"error": {"message": "bad key"}}

    monkeypatch.setattr(providers.requests, "get", lambda *args, **kwargs: ErrorResponse())
    with pytest.raises(providers.ProviderError, match="HTTP 401"):
        providers.fetch_models(_settings(llm_provider="openai", llm_key="bad"))


# ---------------------------------------------------------------------------
# Diagnostics helpers
# ---------------------------------------------------------------------------


def test_parse_json_object_tolerates_fences_and_prose():
    assert pipeline.parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert pipeline.parse_json_object('Here is the result: {"a": {"b": 2}} Thanks.') == {
        "a": {"b": 2}
    }
    with pytest.raises(ValueError):
        pipeline.parse_json_object("no json here")
    with pytest.raises(ValueError):
        pipeline.parse_json_object('{"broken": ')
    with pytest.raises(ValueError):
        pipeline.parse_json_object("[1, 2, 3]")


def test_normalize_diagnosis_and_levels():
    assert pipeline.normalize_confidence("high") == "High"
    assert pipeline.normalize_confidence("LOW") == "Low"
    assert pipeline.normalize_confidence("sort of") == "Medium"
    assert pipeline.normalize_severity("critical") == "Critical"
    assert pipeline.normalize_severity("HIGH impact") == "High"
    assert pipeline.normalize_severity("") == "Medium"
    assert pipeline.normalize_severity("low") == "Low"

    normalized = pipeline.normalize_diagnosis(
        {
            "primary_pattern": "p1",
            "confidence": "high",
            "severity": "critical",
            "secondary_patterns": ["P06", "P06", "P01", "bad", "P07"],
            "reasoning": "Single reasoning string",
            "fixes": ["Fix one", "Fix one", "Fix two"],
            "verification": "Check it",
            "missing_info": "Logs",
        }
    )
    assert normalized["primary_pattern"] == "P01"
    assert normalized["confidence"] == "High"
    assert normalized["severity"] == "Critical"
    assert normalized["secondary_patterns"] == ["P06", "P07"]
    assert normalized["reasoning"] == ["Single reasoning string"]
    assert normalized["structural_fix"] == ["Fix one", "Fix two"]
    assert normalized["verification_steps"] == ["Check it"]
    assert normalized["missing_information"] == ["Logs"]

    with pytest.raises(ValueError):
        pipeline.normalize_diagnosis({"primary_pattern": "P99"})
    with pytest.raises(ValueError):
        pipeline.normalize_diagnosis({})


def test_derive_title_and_prompt_builder():
    assert pipeline.derive_title("Some description", "  My   label  ") == "My label"
    assert pipeline.derive_title("First line of the failure\nSecond line", "") == "First line of the failure"
    long_line = "x" * 100
    derived = pipeline.derive_title(long_line, "")
    assert len(derived) <= 68 and derived.endswith("…")
    assert pipeline.derive_title("   \n  ", "") == "RAG failure diagnosis"
    assert pipeline.derive_title("", "Label") == "Label"

    hints = patterns.suggest_patterns(BITCOIN_DESCRIPTION)
    prompt = pipeline.build_user_prompt("The model invents Bitcoin support.", "No logs.", hints)
    assert "The model invents Bitcoin support." in prompt
    assert "No logs." in prompt
    assert "P01" in prompt
    no_hints = pipeline.build_user_prompt("Something odd.", "", [])
    assert "No strong keyword hints found." in no_hints
    assert "Not provided" in no_hints


def test_system_prompt_contains_all_patterns():
    for pattern in patterns.PATTERNS:
        assert f"{pattern['id']}: {pattern['name']}" in pipeline.DIAGNOSIS_SYSTEM_PROMPT
    assert "P01-P12" in pipeline.DIAGNOSIS_SYSTEM_PROMPT
    assert "primary_pattern" in pipeline.DIAGNOSIS_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# Diagnosis agent
# ---------------------------------------------------------------------------


def test_agent_retries_on_invalid_json_then_succeeds(monkeypatch):
    replies = iter(["not json at all", json.dumps(DIAG_JSON)])
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(messages)
        return next(replies)

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    data, error = pipeline.run_diagnosis_agent(_settings(), "user prompt")
    assert data["primary_pattern"] == "P01"
    assert error is None
    assert len(calls) == 2
    assert "could not be parsed as JSON" in calls[1][0]["content"] or "rejected" in calls[1][0]["content"]


def test_agent_retries_on_unknown_pattern_id(monkeypatch):
    bad = dict(DIAG_JSON, primary_pattern="P99")
    replies = iter([json.dumps(bad), json.dumps(DIAG_JSON)])
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(messages)
        return next(replies)

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    data, error = pipeline.run_diagnosis_agent(_settings(), "user prompt")
    assert data["primary_pattern"] == "P01"
    assert error is None
    assert len(calls) == 2
    assert "primary_pattern" in calls[1][0]["content"]


def test_agent_persistent_invalid_json_returns_error(monkeypatch):
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(1)
        return "still not json"

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    data, error = pipeline.run_diagnosis_agent(_settings(), "user prompt")
    assert data is None
    assert error and "JSON" in error
    assert len(calls) == 2


def test_agent_provider_error_returns_error_without_retry(monkeypatch):
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(1)
        raise providers.ProviderError("rate limited")

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    data, error = pipeline.run_diagnosis_agent(_settings(), "user prompt")
    assert data is None
    assert error == "rate limited"
    assert len(calls) == 1


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------


def test_pipeline_full_run(monkeypatch):
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(system)
        return json.dumps(DIAG_JSON)

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    settings = _settings()
    events, final = _run(settings, context="Logs: no errors.")
    kinds = [kind for kind, _ in events]
    assert "status" in kinds and "step" in kinds and kinds[-1] == "final"
    assert sum(1 for kind in kinds if kind == "step") == 3
    assert len(calls) == 1
    assert calls[0] == pipeline.DIAGNOSIS_SYSTEM_PROMPT

    assert final["status"] == "ok"
    meta = final["metadata"]
    assert meta["title"] == "Bitcoin payment hallucination"
    assert meta["description"] == BITCOIN_DESCRIPTION
    assert meta["context"] == "Logs: no errors."
    assert meta["llm_provider"] == "OpenRouter"
    assert meta["llm_model"] == "openai/gpt-6.2-sol"
    assert meta["primary_id"] == "P01"
    assert meta["primary_name"] == "Retrieval hallucination / grounding drift"
    assert meta["confidence"] == "High"
    assert meta["severity"] == "High"
    assert meta["created_at"]

    diagnosis = final["diagnosis"]
    assert diagnosis["primary_pattern"] == "P01"
    assert diagnosis["secondary_patterns"] == ["P06", "P07"]
    assert diagnosis["structural_fix"][0].startswith("Require answers")
    assert final["pattern"]["id"] == "P01"
    assert final["pattern"]["checks"]
    assert [item["id"] for item in final["secondary_details"]] == ["P06", "P07"]
    assert final["local_hints"][0]["id"] == "P01"
    assert final["warnings"] == []

    trace = final["trace"]
    assert [entry["agent"] for entry in trace] == [
        "Pattern Matcher",
        "Diagnosis Agent",
        "Report Builder",
    ]
    assert all(entry["status"] == "ok" for entry in trace)

    html = final["report_html"]
    assert html.startswith("<!DOCTYPE html>")
    assert "Faultline" in html
    assert "P01" in html
    assert "Minimal structural fix" in html
    assert "Bitcoin" in html
    assert "Verification steps" in html
    assert "not an authoritative root-cause determination" in html
    markdown = final["report_markdown"]
    assert markdown.startswith("# Bitcoin payment hallucination")
    assert "**Primary pattern:** P01" in markdown
    assert "## Minimal structural fix" in markdown


def test_pipeline_derives_title_without_label(monkeypatch):
    monkeypatch.setattr(providers, "complete_chat", lambda *args, **kwargs: json.dumps(DIAG_JSON))
    events, final = _run(_settings(), label="")
    assert final["status"] == "ok"
    expected_title = pipeline.derive_title(BITCOIN_DESCRIPTION, "")
    assert final["metadata"]["title"] == expected_title
    assert expected_title.startswith("The FAQ does not mention Bitcoin")
    assert expected_title.endswith("…")


def test_pipeline_hint_mismatch_adds_warning(monkeypatch):
    monkeypatch.setattr(providers, "complete_chat", lambda *args, **kwargs: json.dumps(DIAG_JSON))
    events, final = _run(
        _settings(), description=DEPLOY_DESCRIPTION, label="Deploy 500s"
    )
    assert final["status"] == "ok"
    assert final["metadata"]["primary_id"] == "P01"
    assert final["local_hints"][0]["id"] == "P10"
    assert len(final["warnings"]) == 1
    assert "Local keyword hints point to P10" in final["warnings"][0]
    assert "Notes" not in final["report_html"] or "Note: Local keyword hints point to P10" in final["report_html"]


def test_pipeline_empty_description_returns_error(monkeypatch):
    def fail(*args, **kwargs):  # pragma: no cover - must not run
        raise AssertionError("model must not be called for an empty description")

    monkeypatch.setattr(providers, "complete_chat", fail)
    events, final = _run(_settings(), description="   \n  ")
    assert final["status"] == "error"
    assert "Describe the failure" in final["error"]
    assert final["trace"] == []
    assert len(events) == 1


def test_pipeline_recovers_from_first_invalid_json(monkeypatch):
    replies = iter(["not json", json.dumps(DIAG_JSON)])
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(1)
        return next(replies)

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    events, final = _run(_settings())
    assert final["status"] == "ok"
    assert final["metadata"]["primary_id"] == "P01"
    assert len(calls) == 2
    assert all(entry["status"] == "ok" for entry in final["trace"])


def test_pipeline_persistent_invalid_json_returns_error(monkeypatch):
    calls = []

    def fake_complete(settings, messages, system=None, max_tokens=2048):
        calls.append(1)
        return "not json"

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    events, final = _run(_settings())
    assert final["status"] == "error"
    assert "could not be completed" in final["error"]
    assert "report_html" not in final
    assert final["trace"][-1]["agent"] == "Diagnosis Agent"
    assert final["trace"][-1]["status"] == "failed"
    assert len(calls) == 2


def test_pipeline_provider_failure_returns_error(monkeypatch):
    def fake_complete(settings, messages, system=None, max_tokens=2048):
        raise providers.ProviderError("Provider rejected the key.")

    monkeypatch.setattr(providers, "complete_chat", fake_complete)
    events, final = _run(_settings())
    assert final["status"] == "error"
    assert "Provider rejected the key." in final["error"]
    assert "report_html" not in final
    assert final["trace"][-1]["status"] == "failed"


def test_pipeline_truncates_very_long_description(monkeypatch):
    monkeypatch.setattr(providers, "complete_chat", lambda *args, **kwargs: json.dumps(DIAG_JSON))
    events, final = _run(_settings(), description="word " * 3000, label="Long case")
    assert final["status"] == "ok"
    assert len(final["metadata"]["description"]) <= pipeline.MAX_DESCRIPTION_CHARS
    assert final["metadata"]["title"] == "Long case"


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def test_level_class_mapping():
    assert report.level_class("Critical") == "high"
    assert report.level_class("high") == "high"
    assert report.level_class("Medium") == "medium"
    assert report.level_class("Low") == "low"
    assert report.level_class("something else") == "medium"


def test_report_html_escapes_user_content_and_warnings():
    payload = _sample_payload(title="<script>alert(1)</script>")
    payload["metadata"]["description"] = "<img src=x onerror=alert(2)>"
    payload["metadata"]["context"] = "<b>log</b> line"
    payload["warnings"] = ["Local keyword hints point to P10, <i>check this</i>."]
    html = report.build_report_html(payload)
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
    assert "<img src=x onerror=alert(2)>" not in html
    assert "&lt;b&gt;log&lt;/b&gt; line" in html
    assert "Note: Local keyword hints point to P10, &lt;i&gt;check this&lt;/i&gt;." in html
    for heading in (
        "Diagnosis",
        "Minimal structural fix",
        "Verification steps",
        "Pattern reference",
        "Local keyword hints",
        "Failure input",
    ):
        assert heading in html
    assert "P01" in html
    assert "Secondary candidates" in html
    assert "P06" in html
    assert "https://" not in html  # no external assets needed


def test_markdown_report_contains_sections_and_fallbacks():
    payload = _sample_payload()
    markdown = report.build_markdown(payload)
    assert markdown.startswith("# Bitcoin payment hallucination")
    assert "**Primary pattern:** P01 — Retrieval hallucination / grounding drift" in markdown
    assert "**Confidence:** High" in markdown
    assert "**Severity:** High" in markdown
    assert "Secondary candidates" in markdown
    assert "## Diagnosis" in markdown
    assert "## Minimal structural fix" in markdown
    assert "## Verification steps" in markdown
    assert "## Local keyword hints" in markdown
    assert "Faultline output is an LLM-assisted hypothesis" in markdown

    empty = _sample_payload()
    empty["diagnosis"]["reasoning"] = []
    empty["diagnosis"]["structural_fix"] = []
    empty["diagnosis"]["verification_steps"] = []
    empty["local_hints"] = []
    empty["secondary_details"] = []
    markdown = report.build_markdown(empty)
    assert "No reasoning was returned." in markdown
    assert "No structural fix was returned." in markdown
    assert "No verification steps were returned." in markdown
    assert "No strong local keyword hints were found." in markdown
    assert "**Primary pattern:**" in markdown


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def test_store_roundtrip_workspace_isolation_and_delete(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/store.sqlite")
    payload = _sample_payload()
    report_id = store.save_diagnosis(engine, "alpha", payload)
    assert report_id >= 1
    assert store.count_diagnoses(engine, "alpha") == 1
    assert store.count_diagnoses(engine, "beta") == 0

    rows = store.list_diagnoses(engine, "alpha")
    assert len(rows) == 1
    assert rows[0]["id"] == report_id
    assert rows[0]["title"] == "Bitcoin payment hallucination"
    assert rows[0]["primary_pattern_id"] == "P01"
    assert rows[0]["primary_pattern_name"] == "Retrieval hallucination / grounding drift"
    assert rows[0]["confidence"] == "High"
    assert rows[0]["severity"] == "High"
    assert "payload" not in rows[0] and "payload_json" not in rows[0]

    record = store.get_diagnosis(engine, "alpha", report_id)
    assert record is not None
    assert record["id"] == report_id
    assert record["title"] == "Bitcoin payment hallucination"
    assert record["payload"]["diagnosis"]["primary_pattern"] == "P01"
    assert record["payload"]["report_html"] == payload["report_html"]
    assert record["payload"]["report_markdown"] == payload["report_markdown"]
    with engine.connect() as conn:
        raw_row = conn.execute(
            store.diagnoses.select().where(store.diagnoses.c.id == report_id)
        ).mappings().first()
    assert "report_html" not in raw_row["payload_json"]
    assert "report_markdown" not in raw_row["payload_json"]
    assert raw_row["payload_json"]["pattern"]["id"] == "P01"

    assert store.get_diagnosis(engine, "beta", report_id) is None
    assert store.delete_diagnosis(engine, "beta", report_id) is False
    assert store.delete_diagnosis(engine, "alpha", report_id) is True
    assert store.delete_diagnosis(engine, "alpha", report_id) is False
    assert store.count_diagnoses(engine, "alpha") == 0
    assert store.get_diagnosis(engine, "alpha", report_id) is None


def test_store_list_orders_newest_first_and_delete_all(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/order.sqlite")
    first = store.save_diagnosis(engine, "ws", _sample_payload("First"))
    second = store.save_diagnosis(engine, "ws", _sample_payload("Second"))
    rows = store.list_diagnoses(engine, "ws")
    assert [row["title"] for row in rows] == ["Second", "First"]
    assert [row["id"] for row in rows] == [second, first]
    store.save_diagnosis(engine, "other", _sample_payload("Other"))
    assert store.delete_all_diagnoses(engine, "ws") == 2
    assert store.count_diagnoses(engine, "ws") == 0
    assert store.count_diagnoses(engine, "other") == 1


def test_store_engine_creates_parent_directory(tmp_path):
    db_path = tmp_path / "nested" / "folder" / "reports.sqlite"
    engine = store.get_engine(f"sqlite:///{db_path}")
    assert db_path.exists()
    assert store.count_diagnoses(engine, "ws") == 0
    assert store.get_engine(f"sqlite:///{db_path}") is engine
    with pytest.raises(ValueError):
        store.get_engine("")
