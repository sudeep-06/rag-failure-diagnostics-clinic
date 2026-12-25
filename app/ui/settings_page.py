"""Settings page: model provider, API key, model loading and storage."""

from __future__ import annotations

import streamlit as st

from app import providers, store
from app.settings import LLM_PROVIDERS, Settings
from .common import (
    build_settings,
    on_provider_change,
    render_page_head,
    set_flash,
)

MODEL_PLACEHOLDER = "e.g. openai/gpt-6.2-sol, claude-sonnet-5-6, gemini-3.8-flash"


def _model_options(provider: str) -> list[str]:
    preset = LLM_PROVIDERS[provider]
    cached = st.session_state.get("fetched_models", {}).get(f"llm:{provider}", [])
    current = str(st.session_state.get("llm_model") or preset.get("default_model") or "")
    options: list[str] = []
    for item in [current, *preset.get("models", []), *cached]:
        item = str(item)
        if item and item not in options:
            options.append(item)
    return options


def _needs_base_url(provider: str) -> bool:
    preset = LLM_PROVIDERS[provider]
    return bool(preset.get("requires_base_url")) or provider in ("custom", "ollama")


def _active_key_provider() -> str:
    provider = str(st.session_state.get("llm_provider") or "openrouter")
    preset = LLM_PROVIDERS.get(provider, {})
    return provider if preset.get("requires_key") else ""


def _render_key_section(settings: Settings) -> None:
    provider = _active_key_provider()
    with st.container(border=True):
        st.markdown("#### API key")
        if not provider:
            st.caption(
                f"No API key is needed for the current provider ({settings.provider_label()})."
            )
            return
        preset = LLM_PROVIDERS[provider]
        label = str(preset.get("label", provider))
        st.caption(
            "The key stays in this browser session only. On Streamlit Cloud, add it in App settings → Secrets so it loads automatically. One key is enough."
        )
        st.text_input(
            f"{label} API key",
            key=f"key_{provider}",
            type="password",
            placeholder="Paste your key",
            help=f"Used for the {label} provider in your current setup.",
        )


def _test_llm(settings: Settings) -> str:
    text = providers.complete_chat(
        settings,
        [{"role": "user", "content": "Reply with the single word: OK."}],
        system="You are a connection test. Reply with OK.",
        max_tokens=64,
    )
    return (text.strip() or "OK")[:80]


def _render_model(settings: Settings) -> None:
    provider_ids = list(LLM_PROVIDERS.keys())
    provider = str(st.session_state.get("llm_provider") or "openrouter")
    if provider not in provider_ids:
        provider = "openrouter"
    preset = LLM_PROVIDERS[provider]
    preset_label = str(preset.get("label", provider))

    st.caption(
        "The model used by the Diagnosis Agent. Use any OpenAI-compatible provider, Anthropic Claude, Google Gemini or a local Ollama model."
    )

    col_provider, col_model = st.columns([1, 1.35], vertical_alignment="top")
    with col_provider:
        st.selectbox(
            "Provider",
            options=provider_ids,
            index=provider_ids.index(provider),
            format_func=lambda pid: str(LLM_PROVIDERS[pid].get("label", pid)),
            key="llm_provider",
            on_change=on_provider_change,
            help="Pick any provider. You can change it at any time.",
        )
    with col_model:
        options = _model_options(provider)
        current = str(
            st.session_state.get("llm_model") or (options[0] if options else "")
        )
        if options and provider != "custom":
            st.selectbox(
                "Model",
                options=options,
                index=options.index(current) if current in options else 0,
                key="llm_model",
                accept_new_options=True,
                placeholder=MODEL_PLACEHOLDER,
                help="Pick a common model or type any model ID, then press Enter.",
            )
        else:
            st.text_input(
                "Model",
                key="llm_model",
                placeholder=MODEL_PLACEHOLDER,
                help="Enter the exact model ID expected by this provider.",
            )

    if _needs_base_url(provider):
        st.text_input(
            "Base URL",
            key="llm_base_url",
            placeholder="https://your-endpoint/v1",
            help="OpenAI-compatible base URL. For Ollama the default is http://localhost:11434/v1.",
        )

    col_test, col_fetch, _ = st.columns([1.1, 1.4, 1.6], vertical_alignment="center")
    with col_test:
        if st.button("Test connection", key="llm_test", width="stretch"):
            draft = build_settings()
            with st.spinner(f"Testing {preset_label}…"):
                try:
                    reply = _test_llm(draft)
                    st.success(f"Connected. Model replied: {reply}")
                except Exception as exc:  # noqa: BLE001
                    st.error(str(exc))
    with col_fetch:
        if st.button("Load models", key="llm_fetch", width="stretch"):
            draft = build_settings()
            try:
                models = providers.fetch_models(draft)
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))
            else:
                cache = dict(st.session_state.get("fetched_models") or {})
                cache[f"llm:{provider}"] = models
                st.session_state["fetched_models"] = cache
                set_flash(f"Loaded {len(models)} models for {preset_label}.")
                st.rerun()

    if provider == "anthropic":
        st.caption(
            "Claude uses the native Anthropic API. The model list comes from your account when you click Load models."
        )
    if provider in ("custom", "ollama"):
        st.caption("API key is optional for this provider.")


def _render_storage(settings: Settings) -> None:
    st.caption(
        "Finished diagnoses are saved here. SQLite works out of the box; PostgreSQL (for example Neon or Supabase) keeps reports across deployments."
    )
    col_url, col_ws = st.columns([2, 1])
    with col_url:
        st.text_input(
            "Database URL",
            key="db_url",
            placeholder="sqlite:///data/faultline.sqlite",
            help="SQLite or PostgreSQL connection URL. For example: postgresql://user:password@host/db?sslmode=require",
        )
    with col_ws:
        st.text_input(
            "Workspace",
            key="workspace",
            placeholder="default",
            help="Saved diagnoses are grouped by workspace name.",
        )

    if st.button("Test database connection", key="db_test"):
        draft = build_settings()
        try:
            engine = store.get_engine(draft.db_url)
            count = store.count_diagnoses(engine, draft.workspace)
            st.success(
                f"Connected. {count} saved diagnosis record(s) in workspace '{draft.workspace}'."
            )
        except Exception as exc:  # noqa: BLE001
            st.error(f"Database connection failed: {exc}")
    st.caption(
        "Tip: use a PostgreSQL URL to keep saved diagnoses when the app restarts. Never commit database credentials."
    )


def render_settings() -> None:
    render_page_head(
        "Setup",
        "Providers & settings",
        "Bring your own model provider for the diagnosis agent. One key is enough and nothing is locked to a single vendor.",
    )
    settings = build_settings()
    problems = settings.missing_settings()
    if problems:
        st.warning("Some settings are still missing: " + " ".join(problems))
    else:
        st.success(
            f"Ready. Diagnosis model: {settings.provider_label()} · {settings.effective_model()} · "
            f"Workspace: {settings.workspace}"
        )

    _render_key_section(settings)
    st.write("")

    tabs = st.tabs(["Answer model", "Storage & workspace"])
    with tabs[0]:
        _render_model(settings)
    with tabs[1]:
        _render_storage(settings)

    st.caption(
        "Settings apply immediately and stay for this browser session. On Streamlit Cloud, put API keys and DATABASE_URL in app Secrets."
    )
