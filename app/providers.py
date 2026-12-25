"""Provider-agnostic chat client and model list helper."""

from __future__ import annotations

from typing import Any, Iterator

import requests

from .settings import Settings


class ProviderError(RuntimeError):
    """A provider call failed; the message is safe to show to the user."""


def _short_error(exc: Exception, limit: int = 400) -> str:
    message = " ".join(str(exc).split())
    return message[:limit] + ("…" if len(message) > limit else "")


def _require_base_url(base_url: str, label: str) -> str:
    url = (base_url or "").strip()
    if not url:
        raise ProviderError(f"Add a base URL for {label} in Settings.")
    return url


def _response_json(response: requests.Response) -> dict[str, Any]:
    if response.status_code >= 400:
        detail = ""
        try:
            body = response.json()
            if isinstance(body.get("error"), dict):
                detail = body["error"].get("message", "")
            else:
                detail = body.get("error") or body.get("detail") or body.get("message") or ""
        except Exception:  # noqa: BLE001
            detail = (response.text or "")[:200]
        raise ProviderError(
            f"Model list request failed (HTTP {response.status_code}): {detail or response.reason}"
        )
    try:
        data = response.json()
    except Exception as exc:  # noqa: BLE001
        raise ProviderError("Provider returned invalid JSON for the model list.") from exc
    return data if isinstance(data, dict) else {}


def _clean_messages(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Keep valid user/assistant turns and merge consecutive same-role turns."""
    cleaned: list[dict[str, str]] = []
    for message in messages:
        role = message.get("role")
        content = str(message.get("content") or "").strip()
        if role not in ("user", "assistant") or not content:
            continue
        if cleaned and cleaned[-1]["role"] == role:
            cleaned[-1]["content"] = f"{cleaned[-1]['content']}\n\n{content}"
        else:
            cleaned.append({"role": role, "content": content})
    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)
    return cleaned


def _stream_anthropic(
    api_key: str, model: str, messages: list[dict[str, Any]], system: str | None, max_tokens: int
) -> Iterator[str]:
    if not api_key:
        raise ProviderError("Add an API key for Anthropic (Claude) in Settings.")
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        raise ProviderError("The anthropic package is not installed.") from exc

    clean = _clean_messages(messages)
    if not clean:
        raise ProviderError("No message to send.")
    kwargs: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": clean}
    if system:
        kwargs["system"] = system
    try:
        client = anthropic.Anthropic(api_key=api_key, timeout=120.0)
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                if text:
                    yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001 - SDK raises many error types
        raise ProviderError(f"Anthropic request failed: {_short_error(exc)}") from exc


def _stream_openai_compatible(
    provider_id: str,
    label: str,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict[str, Any]],
    system: str | None,
    max_tokens: int,
) -> Iterator[str]:
    base_url = _require_base_url(base_url, label)
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover
        raise ProviderError("The openai package is not installed.") from exc

    client_kwargs: dict[str, Any] = {
        "api_key": api_key or "not-needed",
        "base_url": base_url,
        "timeout": 120.0,
        "max_retries": 1,
    }
    if provider_id == "openrouter":
        client_kwargs["default_headers"] = {
            "HTTP-Referer": "https://github.com/sudeep-06/rag-failure-diagnostics-clinic",
            "X-Title": "Faultline · RAG Failure Clinic",
        }
    client = OpenAI(**client_kwargs)

    payload_messages: list[dict[str, str]] = []
    if system:
        payload_messages.append({"role": "system", "content": system})
    payload_messages.extend(_clean_messages(messages))

    try:
        stream = client.chat.completions.create(
            model=model, messages=payload_messages, stream=True
        )
        for event in stream:
            choices = getattr(event, "choices", None) or []
            if not choices:
                continue
            delta = getattr(choices[0], "delta", None)
            content = getattr(delta, "content", None)
            if content:
                yield content
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"{label} request failed: {_short_error(exc)}") from exc


def stream_chat(
    settings: Settings,
    messages: list[dict[str, Any]],
    system: str | None = None,
    max_tokens: int = 2048,
) -> Iterator[str]:
    """Stream a chat completion from the configured provider."""
    provider = settings.provider_id()
    preset = settings.provider_preset()
    label = str(preset.get("label", provider))
    model = settings.effective_model()
    if not model:
        raise ProviderError(f"Choose a model for {label} in Settings.")
    api_key = settings.effective_key()
    if preset.get("requires_key") and not api_key:
        raise ProviderError(f"Add an API key for {label} in Settings.")

    if preset.get("compat") == "anthropic":
        yield from _stream_anthropic(api_key, model, messages, system, max_tokens)
        return
    yield from _stream_openai_compatible(
        provider,
        label,
        api_key,
        settings.effective_base_url(),
        model,
        messages,
        system,
        max_tokens,
    )


def complete_chat(
    settings: Settings,
    messages: list[dict[str, Any]],
    system: str | None = None,
    max_tokens: int = 2048,
) -> str:
    return "".join(stream_chat(settings, messages, system=system, max_tokens=max_tokens))


def fetch_models(settings: Settings) -> list[str]:
    """Fetch available model ids for the configured provider."""
    provider_id = settings.provider_id()
    preset = settings.provider_preset()
    presets_list = [str(item) for item in preset.get("models", [])]
    label = str(preset.get("label", provider_id))

    api_key = settings.effective_key()
    if preset.get("requires_key") and not api_key:
        raise ProviderError(f"Add an API key for {label} first.")

    if preset.get("compat") == "anthropic":
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=api_key, timeout=30.0)
            page = client.models.list(limit=100)
            models = [str(item.id) for item in page.data if getattr(item, "id", None)]
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Anthropic model list failed: {_short_error(exc)}") from exc
        return models or presets_list

    base_url = settings.effective_base_url()
    if not base_url:
        raise ProviderError(f"Add a base URL for {label} first.")
    url = base_url.rstrip("/") + "/models"
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        response = requests.get(url, headers=headers, timeout=20)
    except requests.RequestException as exc:
        raise ProviderError(f"Could not reach {label}: {_short_error(exc)}") from exc
    body = _response_json(response)

    raw_models: list[str] = []
    for key in ("data", "models"):
        entries = body.get(key)
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict):
                    name = entry.get("id") or entry.get("name") or entry.get("model")
                    if name:
                        raw_models.append(str(name))
                elif isinstance(entry, str):
                    raw_models.append(entry)
            if raw_models:
                break

    if provider_id == "google":
        raw_models = [
            name.split("/", 1)[1] if name.startswith("models/") else name
            for name in raw_models
        ]
    models = sorted({name for name in raw_models if name})

    excluded = (
        "embed",
        "whisper",
        "tts",
        "audio",
        "speech",
        "transcribe",
        "realtime",
        "image",
        "dall-e",
        "moderation",
        "guard",
    )
    filtered = [name for name in models if not any(word in name.lower() for word in excluded)]
    if filtered:
        models = filtered

    return models[:500] or presets_list
