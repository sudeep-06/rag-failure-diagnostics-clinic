"""Provider presets and user settings for Faultline.

The app is provider-agnostic. The diagnosis model can use OpenAI, Anthropic
Claude, Google Gemini, OpenRouter, Groq, Mistral, DeepSeek, xAI, Together,
Ollama or any custom OpenAI-compatible endpoint.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

DEFAULT_DB_URL = "sqlite:///data/faultline.sqlite"
GOOGLE_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

LLM_PROVIDERS: dict[str, dict[str, Any]] = {
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "env": ("OPENROUTER_API_KEY",),
        "default_model": "nvidia/nemotron-3.5-super-vl:free",
        "models": [
            "nvidia/nemotron-3.5-super-vl:free",
            "openai/gpt-6.2-sol",
            "anthropic/claude-sonnet-5-6",
            "google/gemini-3.8-flash",
            "meta-llama/llama-3.3-70b-instruct",
        ],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "env": ("OPENAI_API_KEY",),
        "default_model": "gpt-6.2-sol",
        "models": ["gpt-6.2-sol", "gpt-6.3-astra", "gpt-6.1-terra", "gpt-6-luna"],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "base_url": "",
        "env": ("ANTHROPIC_API_KEY",),
        "default_model": "claude-sonnet-5-6",
        "models": [
            "claude-sonnet-5-6",
            "claude-opus-5-6",
            "claude-haiku-5-5",
            "claude-fable-5-2",
        ],
        "compat": "anthropic",
        "requires_key": True,
        "requires_base_url": False,
    },
    "google": {
        "label": "Google Gemini",
        "base_url": GOOGLE_OPENAI_BASE_URL,
        "env": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "default_model": "gemini-3.8-flash",
        "models": [
            "gemini-3.8-flash",
            "gemini-4-neon",
            "gemini-4-argon",
            "gemini-4-hydrogen",
            "gemini-4-carbon",
        ],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "groq": {
        "label": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "env": ("GROQ_API_KEY",),
        "default_model": "openai/gpt-oss-120b",
        "models": ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.3-70b-versatile"],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "mistral": {
        "label": "Mistral AI",
        "base_url": "https://api.mistral.ai/v1",
        "env": ("MISTRAL_API_KEY",),
        "default_model": "mistral-large-latest",
        "models": [
            "mistral-large-latest",
            "mistral-medium-latest",
            "mistral-small-latest",
            "codestral-latest",
        ],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "env": ("DEEPSEEK_API_KEY",),
        "default_model": "deepseek-flash",
        "models": ["deepseek-flash", "deepseek-v4-pro"],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "xai": {
        "label": "xAI (Grok)",
        "base_url": "https://api.x.ai/v1",
        "env": ("XAI_API_KEY",),
        "default_model": "grok-4.7",
        "models": ["grok-4.7"],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "together": {
        "label": "Together AI",
        "base_url": "https://api.together.ai/v1",
        "env": ("TOGETHER_API_KEY",),
        "default_model": "deepseek-ai/DeepSeek-V4.1-Flash",
        "models": [
            "deepseek-ai/DeepSeek-V4.1-Flash",
            "MiniMaxAI/MiniMax-M3.1-Flash",
        ],
        "compat": "openai",
        "requires_key": True,
        "requires_base_url": False,
    },
    "ollama": {
        "label": "Ollama (local / cloud)",
        "base_url": "http://localhost:11434/v1",
        "env": ("OLLAMA_API_KEY",),
        "default_model": "llama3.2",
        "models": ["llama3.2", "mistral", "phi3", "qwen3", "gemma3"],
        "compat": "openai",
        "requires_key": False,
        "requires_base_url": False,
    },
    "custom": {
        "label": "Custom OpenAI-compatible",
        "base_url": "",
        "env": ("CUSTOM_API_KEY",),
        "default_model": "",
        "models": [],
        "compat": "openai",
        "requires_key": False,
        "requires_base_url": True,
    },
}

ALL_PROVIDER_IDS: tuple[str, ...] = tuple(sorted(LLM_PROVIDERS))


def read_secret(name: str) -> str:
    """Read a value from Streamlit secrets, then from the environment."""
    try:  # Streamlit is optional for core tests.
        import streamlit as st

        try:
            if name in st.secrets:
                value = str(st.secrets[name]).strip()
                if value:
                    return value
        except Exception:  # noqa: BLE001
            pass
    except Exception:  # noqa: BLE001
        pass
    return (os.getenv(name) or "").strip()


def env_key_for(provider_id: str) -> str:
    preset = LLM_PROVIDERS.get(provider_id) or {}
    for env_name in preset.get("env", ()):
        value = read_secret(env_name)
        if value:
            return value
    return ""


def load_default_keys() -> dict[str, str]:
    """Collect provider API keys from Streamlit secrets and env vars."""
    keys: dict[str, str] = {}
    for provider_id in ALL_PROVIDER_IDS:
        key = env_key_for(provider_id)
        if key:
            keys[provider_id] = key
    return keys


def default_workspace() -> str:
    return (
        read_secret("FAULTLINE_WORKSPACE")
        or read_secret("DIAG_WORKSPACE")
        or "default"
    )


@dataclass
class Settings:
    """All runtime settings for one workspace."""

    llm_provider: str = "openrouter"
    llm_model: str = ""
    llm_key: str = ""
    llm_base_url: str = ""

    db_url: str = DEFAULT_DB_URL
    workspace: str = field(default_factory=default_workspace)

    # -- resolved helpers ---------------------------------------------------
    def provider_id(self) -> str:
        return self.llm_provider if self.llm_provider in LLM_PROVIDERS else "openrouter"

    def provider_preset(self) -> dict[str, Any]:
        return LLM_PROVIDERS[self.provider_id()]

    def provider_label(self) -> str:
        return str(self.provider_preset().get("label", self.provider_id()))

    def effective_model(self) -> str:
        model = (self.llm_model or "").strip()
        return model or str(self.provider_preset().get("default_model", ""))

    def effective_base_url(self) -> str:
        base_url = (self.llm_base_url or "").strip()
        return base_url or str(self.provider_preset().get("base_url", ""))

    def effective_key(self) -> str:
        return (self.llm_key or "").strip()

    # Convenience aliases
    def effective_llm_model(self) -> str:
        return self.effective_model()

    def effective_llm_base_url(self) -> str:
        return self.effective_base_url()

    def missing_settings(self) -> list[str]:
        """Return human-readable problems that block a diagnosis."""
        preset = self.provider_preset()
        label = str(preset.get("label", self.provider_id()))
        problems: list[str] = []
        if preset.get("requires_model", True) and not self.effective_model():
            problems.append(f"Choose a model for the diagnosis agent ({label}).")
        if preset.get("requires_base_url") and not self.effective_base_url():
            problems.append(f"Add a base URL for the diagnosis agent ({label}).")
        if preset.get("requires_key") and not self.effective_key():
            problems.append(f"Add an API key for {label}.")
        return problems

    def is_ready(self) -> bool:
        return not self.missing_settings()
