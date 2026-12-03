"""Thin, optional LLM client (Anthropic, OpenAI or OpenRouter) using plain HTTPS.

If no API key is configured, is_configured() is False and every caller uses its
rule-based fallback. API keys are read from the server environment only.
"""
import json

import requests
from django.conf import settings

DEFAULT_MODELS = {"anthropic": "claude-sonnet-5-5", "openai": "gpt-4o-mini", "openrouter": "openai/gpt-4o-mini"}
TIMEOUT = 40


class LLMError(Exception):
    pass


def provider():
    chosen = (settings.LLM_PROVIDER or "").lower()
    if chosen == "none":
        return None
    if chosen == "anthropic" and settings.ANTHROPIC_API_KEY:
        return "anthropic"
    if chosen == "openai" and settings.OPENAI_API_KEY:
        return "openai"
    if chosen == "openrouter" and settings.OPENROUTER_API_KEY:
        return "openrouter"
    if not chosen:
        if settings.ANTHROPIC_API_KEY:
            return "anthropic"
        if settings.OPENAI_API_KEY:
            return "openai"
        if settings.OPENROUTER_API_KEY:
            return "openrouter"
    return None


def is_configured():
    return provider() is not None


def model_name():
    return settings.LLM_MODEL or DEFAULT_MODELS.get(provider() or "", "")


def complete(system, messages, max_tokens=700, image=None):
    """messages: [{"role": "user"|"assistant", "content": str}]. image: (base64_str, media_type) or None."""
    prov = provider()
    if prov is None:
        raise LLMError("No LLM provider configured.")
    msgs = [dict(m) for m in messages]
    try:
        if prov == "anthropic":
            if image:
                b64, media = image
                last = msgs[-1]
                last["content"] = [
                    {"type": "image", "source": {"type": "base64", "media_type": media, "data": b64}},
                    {"type": "text", "text": last["content"]},
                ]
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
                         "content-type": "application/json"},
                json={"model": model_name(), "max_tokens": max_tokens, "system": system, "messages": msgs},
                timeout=TIMEOUT)
            resp.raise_for_status()
            return "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text").strip()
        if image:
            b64, media = image
            last = msgs[-1]
            last["content"] = [
                {"type": "text", "text": last["content"]},
                {"type": "image_url", "image_url": {"url": f"data:{media};base64,{b64}"}},
            ]
        if prov == "openrouter":
            url, key = "https://openrouter.ai/api/v1/chat/completions", settings.OPENROUTER_API_KEY
            extra = {"HTTP-Referer": "http://localhost:5173", "X-Title": "ArtMind"}
        else:
            url, key, extra = "https://api.openai.com/v1/chat/completions", settings.OPENAI_API_KEY, {}
        payload = {"model": model_name(), "max_tokens": max_tokens,
                   "messages": [{"role": "system", "content": system}] + msgs}
        if prov == "openrouter":
            # Nemotron 3.5 Super VL spends the output allowance on hidden
            # reasoning by default, which can leave message.content empty.
            payload["max_tokens"] = max(max_tokens, 256)
            if model_name() == "nvidia/nemotron-3.5-super-vl:free":
                payload["reasoning"] = {"enabled": False}
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {key}", "content-type": "application/json", **extra},
            json=payload,
            timeout=TIMEOUT)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"].get("content")
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        if not isinstance(content, str) or not content.strip():
            raise LLMError("The model returned no text response.")
        return content.strip()
    except (requests.RequestException, KeyError, ValueError, IndexError) as exc:
        raise LLMError(str(exc)) from exc


def complete_json(system, messages, max_tokens=400, image=None):
    text = complete(system, messages, max_tokens=max_tokens, image=image)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError("Model did not return JSON.")
    try:
        return json.loads(text[start:end + 1])
    except ValueError as exc:
        raise LLMError("Invalid JSON from model.") from exc
