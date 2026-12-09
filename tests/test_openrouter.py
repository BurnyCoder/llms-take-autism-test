from llms_take_autism_test.openrouter import requested_model_ids, resolve_models


def test_resolve_models_prefers_exact_matches() -> None:
    catalog = [
        {
            "id": "anthropic/claude-opus-4.6",
            "name": "Claude Opus 4.6",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "openai/gpt-5.4",
            "name": "GPT-5.4",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "google/gemini-3.1-pro-preview",
            "name": "Gemini 3.1 Pro Preview",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "meta-llama/llama-4-maverick",
            "name": "Llama 4 Maverick",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "deepseek/deepseek-v3.2",
            "name": "DeepSeek V3.2",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "z-ai/glm-5.1",
            "name": "GLM 5.1",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "qwen/qwen3-max-thinking",
            "name": "Qwen3 Max Thinking",
            "created": 2,
            "context_length": 1000,
        },
        {
            "id": "mistralai/mistral-large-2512",
            "name": "Mistral Large 3 2512",
            "created": 2,
            "context_length": 1000,
        },
    ]

    resolved = resolve_models(catalog)

    assert len(resolved) == 8
    assert resolved[0].resolved_id == "anthropic/claude-opus-4.6"
    assert resolved[-1].resolved_id == "mistralai/mistral-large-2512"


def test_resolve_exact_frontier_9_marks_missing_ids_unavailable() -> None:
    catalog = [
        {
            "id": model_id,
            "name": model_id.split("/")[-1],
            "created": 2,
            "context_length": 1000,
        }
        for model_id in requested_model_ids("exact_frontier_9")
        if model_id != "x-ai/grok-4.20"
    ]

    resolved = resolve_models(catalog, model_set="exact_frontier_9")

    assert len(resolved) == 9
    assert resolved[0].resolved_id == "anthropic/claude-opus-4.6"
    assert resolved[-1].preferred_id == "x-ai/grok-4.20"
    assert resolved[-1].available is False
    assert resolved[-1].resolution_error == "Exact model id unavailable in OpenRouter catalog"


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


def test_chat_completion_reads_max_tokens_from_env_and_returns_metadata(monkeypatch) -> None:
    from llms_take_autism_test import openrouter

    sent: dict = {}

    def _fake_post(url: str, **kwargs: object) -> _FakeResponse:
        sent.update(kwargs["json"])  # type: ignore[arg-type]
        return _FakeResponse(
            {
                "choices": [
                    {"message": {"content": "1\tDefinitely Agree"}, "finish_reason": "length"}
                ],
                "usage": {
                    "completion_tokens": 500,
                    "completion_tokens_details": {"reasoning_tokens": 480},
                },
            }
        )

    monkeypatch.setenv("OPENROUTER_MAX_TOKENS", "4096")
    monkeypatch.setattr(openrouter.httpx, "post", _fake_post)

    result = openrouter.chat_completion(api_key="k", model_id="m/x", messages=[])

    assert sent["max_tokens"] == 4096
    assert sent["temperature"] == 0
    assert result.content == "1\tDefinitely Agree"
    assert result.finish_reason == "length"
    assert result.usage["completion_tokens_details"]["reasoning_tokens"] == 480


def test_chat_completion_default_max_tokens_matches_completed_runs(monkeypatch) -> None:
    from llms_take_autism_test import openrouter

    sent: dict = {}
    monkeypatch.delenv("OPENROUTER_MAX_TOKENS", raising=False)
    monkeypatch.setattr(
        openrouter.httpx,
        "post",
        lambda url, **kwargs: (
            sent.update(kwargs["json"])
            or _FakeResponse({"choices": [{"message": {"content": None}}]})
        ),
    )

    result = openrouter.chat_completion(api_key="k", model_id="m/x", messages=[])

    assert sent["max_tokens"] == 500
    assert result.content == ""
