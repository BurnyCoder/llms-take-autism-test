"""OpenRouter access: model catalog, model resolution, and chat-completion requests.

Global context: `runner.run_benchmark` resolves the requested model set against the live
catalog (GET /models, https://openrouter.ai/docs/api-reference/list-available-models), then
sends one POST /chat/completions per model × condition × chunk
(https://openrouter.ai/docs/api-reference/chat-completion) with the settings from
`request_settings`. These are the only network calls that cost money.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from llms_take_autism_test.config import (
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL_SET,
    EXACT_FRONTIER_9_MODELS,
    MODEL_SET_CHOICES,
    OPENROUTER_BASE_URL,
    OPENROUTER_REFERER,
    OPENROUTER_TITLE,
    PILOT_MODEL_FAMILIES,
    PROVIDER_PINS,
    REQUEST_SEED,
)
from llms_take_autism_test.types import (
    ExactModelSpec,
    ModelFamilySpec,
    ModelSetName,
    ResolvedModel,
)

# Substrings that exclude a catalog id from the pilot fallback: non-text, guard, coding-only
# models, and `:free` variants (rate-limited duplicates of paid ids).
SKIP_MODEL_TOKENS = ("image", "audio", "guard", "coder", "vision", "lyria", ":free")


def require_api_key() -> str:
    """The `OPENROUTER_API_KEY` environment variable (set it in `.env`); raise if it is missing."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    return api_key


def fetch_model_catalog() -> list[dict[str, Any]]:
    """The public OpenRouter model list (`data` array of GET /models); needs no API key and is
    free."""
    response = httpx.get(f"{OPENROUTER_BASE_URL}/models", timeout=60.0)
    response.raise_for_status()
    payload = response.json()
    return payload["data"]


def resolve_models(
    catalog: list[dict[str, Any]],
    model_set: ModelSetName = DEFAULT_MODEL_SET,
) -> list[ResolvedModel]:
    """Map a model set onto catalog entries.

    `pilot` allows keyword fallback when a preferred id is gone; `exact_frontier_9` does not, and
    marks missing ids `available=False` so the run records them instead of silently substituting.
    """
    if model_set not in MODEL_SET_CHOICES:
        raise ValueError(f"Unsupported model set: {model_set}")
    if model_set == "pilot":
        return _resolve_family_models(catalog)
    return _resolve_exact_models(catalog)


def requested_model_ids(model_set: ModelSetName = DEFAULT_MODEL_SET) -> list[str]:
    """The OpenRouter ids a model set asks for, before any resolution (stored in the manifest)."""
    if model_set == "pilot":
        return [spec.preferred_id for spec in PILOT_MODEL_FAMILIES]
    if model_set == "exact_frontier_9":
        return [spec.model_id for spec in EXACT_FRONTIER_9_MODELS]
    raise ValueError(f"Unsupported model set: {model_set}")


def _resolve_family_models(catalog: list[dict[str, Any]]) -> list[ResolvedModel]:
    """Pilot preset: the preferred id if listed, else `_resolve_fallback`, else unavailable."""
    resolved = []
    by_id = {entry["id"]: entry for entry in catalog}
    for spec in PILOT_MODEL_FAMILIES:
        exact = by_id.get(spec.preferred_id)
        if exact is not None:
            resolved.append(_resolved_model(spec, exact))
            continue
        fallback = _resolve_fallback(spec, catalog)
        if fallback is None:
            resolved.append(
                ResolvedModel(
                    family=spec.family,
                    vendor=spec.vendor,
                    label=spec.label,
                    preferred_id=spec.preferred_id,
                    resolved_id=None,
                    resolved_name=None,
                    context_length=None,
                    available=False,
                    resolution_error="Could not resolve any compatible model",
                )
            )
            continue
        resolved.append(_resolved_model(spec, fallback))
    return resolved


def _resolve_exact_models(catalog: list[dict[str, Any]]) -> list[ResolvedModel]:
    """Exact preset: each id must be listed verbatim; otherwise the model is marked unavailable."""
    resolved = []
    by_id = {entry["id"]: entry for entry in catalog}
    for spec in EXACT_FRONTIER_9_MODELS:
        exact = by_id.get(spec.model_id)
        if exact is None:
            resolved.append(
                ResolvedModel(
                    family=spec.family,
                    vendor=spec.vendor,
                    label=spec.label,
                    preferred_id=spec.model_id,
                    resolved_id=None,
                    resolved_name=None,
                    context_length=None,
                    available=False,
                    resolution_error="Exact model id unavailable in OpenRouter catalog",
                )
            )
            continue
        resolved.append(_resolved_exact_model(spec, exact))
    return resolved


def _resolve_fallback(
    spec: ModelFamilySpec, catalog: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Newest (`created` timestamp) same-vendor text model whose id contains every fallback
    keyword; if none matches, the vendor's newest text model; None if the vendor has none."""
    candidates = []
    for entry in catalog:
        model_id = entry["id"].lower()
        if not model_id.startswith(f"{spec.vendor}/"):
            continue
        if any(token in model_id for token in SKIP_MODEL_TOKENS):
            continue
        if not all(keyword in model_id for keyword in spec.fallback_keywords):
            continue
        candidates.append(entry)

    if not candidates:
        for entry in catalog:
            model_id = entry["id"].lower()
            if model_id.startswith(f"{spec.vendor}/") and not any(
                token in model_id for token in SKIP_MODEL_TOKENS
            ):
                candidates.append(entry)

    if not candidates:
        return None

    return sorted(candidates, key=lambda entry: entry.get("created", 0), reverse=True)[0]


def _resolved_model(spec: ModelFamilySpec, entry: dict[str, Any]) -> ResolvedModel:
    """`ResolvedModel` for a pilot spec and the catalog entry chosen for it."""
    return ResolvedModel(
        family=spec.family,
        vendor=spec.vendor,
        label=spec.label,
        preferred_id=spec.preferred_id,
        resolved_id=entry["id"],
        resolved_name=entry.get("name", entry["id"]),
        context_length=entry.get("context_length"),
    )


def _resolved_exact_model(spec: ExactModelSpec, entry: dict[str, Any]) -> ResolvedModel:
    """`ResolvedModel` for an exact spec and its catalog entry."""
    return ResolvedModel(
        family=spec.family,
        vendor=spec.vendor,
        label=spec.label,
        preferred_id=spec.model_id,
        resolved_id=entry["id"],
        resolved_name=entry.get("name", entry["id"]),
        context_length=entry.get("context_length"),
    )


@dataclass(slots=True)
class CompletionResult:
    """Visible text plus the provider metadata needed to diagnose truncation.

    OpenRouter counts reasoning tokens against `max_tokens`, so an empty or cut-off `content`
    with `finish_reason == "length"` means the budget ran out
    (https://openrouter.ai/docs/use-cases/reasoning-tokens).
    """

    content: str
    finish_reason: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    provider: str | None = None  # serving provider reported by OpenRouter, e.g. "OpenAI"
    served_model: str | None = None  # model id OpenRouter reports it actually used

    def metadata(self) -> dict[str, Any]:
        """Everything except the text, saved next to each raw completion as `*.meta.json`."""
        return {
            "finish_reason": self.finish_reason,
            "usage": self.usage,
            "provider": self.provider,
            "served_model": self.served_model,
        }


def max_tokens_from_env() -> int:
    """`OPENROUTER_MAX_TOKENS` if set, else `DEFAULT_MAX_TOKENS` (500, the value of R1–R3)."""
    return int(os.environ.get("OPENROUTER_MAX_TOKENS", DEFAULT_MAX_TOKENS))


def request_settings() -> dict[str, Any]:
    """Sampling settings sent with every request; also stored in the run manifest."""
    return {
        "temperature": 0,
        "max_tokens": max_tokens_from_env(),
        "seed": REQUEST_SEED,
        "provider_pins": PROVIDER_PINS,
    }


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.HTTPError),
)
def chat_completion(
    api_key: str, model_id: str, messages: list[dict[str, str]]
) -> CompletionResult:
    """One chat completion (billed by OpenRouter).

    Transport and HTTP errors are retried up to 3 attempts with exponential backoff of 1–8 s
    (tenacity, https://tenacity.readthedocs.io/); `raise_for_status` turns 4xx/5xx into
    `httpx.HTTPStatusError`, a subclass of `httpx.HTTPError`, so they are retried too. The
    `HTTP-Referer` and `X-Title` headers identify the app to OpenRouter
    (https://openrouter.ai/docs/app-attribution).
    """
    response = httpx.post(
        f"{OPENROUTER_BASE_URL}/chat/completions",
        timeout=120.0,
        headers={
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": OPENROUTER_REFERER,
            "X-Title": OPENROUTER_TITLE,
        },
        json=_request_body(model_id, messages),
    )
    response.raise_for_status()
    payload = response.json()
    choice = payload["choices"][0]
    return CompletionResult(
        content=_message_text(choice["message"].get("content")),
        finish_reason=choice.get("finish_reason"),
        usage=payload.get("usage") or {},
        provider=payload.get("provider"),
        served_model=payload.get("model"),
    )


def _request_body(model_id: str, messages: list[dict[str, str]]) -> dict[str, Any]:
    """JSON body: model, messages, temperature 0, `max_tokens`, `seed`, and a `provider` block
    with `allow_fallbacks: false` only for ids pinned in `config.PROVIDER_PINS`."""
    settings = request_settings()
    body = {
        "model": model_id,
        "messages": messages,
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "seed": settings["seed"],
    }
    if model_id in PROVIDER_PINS:
        body["provider"] = {"order": PROVIDER_PINS[model_id], "allow_fallbacks": False}
    return body


def _message_text(content: object) -> str:
    """OpenAI-style content is a string, null, or a list of typed parts."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            chunk.get("text", "")
            for chunk in content
            if isinstance(chunk, dict) and chunk.get("type") == "text"
        )
    raise TypeError(f"Unsupported content payload: {type(content)!r}")
