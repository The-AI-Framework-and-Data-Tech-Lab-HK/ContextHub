import json

import httpx
import pytest
from knowledge_helpers import MemorySink, identity, policy

from contexthub.config import Settings
from contexthub.llm import factory
from contexthub.llm.chat_client import OpenAIChatClient
from contexthub.llm.request_parameters import RequestParameters, SeedPolicy
from contexthub.llm.response_format import RESPONSE_FORMAT_VERSION
from contexthub.llm.retry_policy import RecordedCall, ResponseSchemaError
from contexthub.models.knowledge import canonical_hash


def test_unset_request_archive_fields_preserve_recorded_contract():
    parameters = RequestParameters(
        output_limit_field="max_tokens",
        reasoning_effort=None,
        response_format=None,
        seed=SeedPolicy(support="unknown", enabled=False),
        temperature_supported=True,
    )
    properties = RequestParameters.model_json_schema()["properties"]
    recorded = parameters.model_dump(mode="json")
    for name in ("response_archive_directory", "disabled_unknown_seed_authorization"):
        assert name in properties and name not in recorded


@pytest.mark.asyncio
@pytest.mark.parametrize("thinking", [None, False, True])
@pytest.mark.parametrize("recorded", [False, True])
@pytest.mark.parametrize("structured", [False, True])
async def test_thinking_setting_reaches_http_and_recorded_request_hash(
    monkeypatch, thinking, recorded, structured
):
    requests = []
    answer = '{"ok": true}' if structured else "ok"
    raw_answer = "<think>Check the evidence.</think>\n" + answer if structured else answer
    parameters = RequestParameters(
        output_limit_field="max_completion_tokens",
        reasoning_effort="low",
        response_format="json_object",
        seed=SeedPolicy(
            support="unsupported", enabled=False, evidence_reference="fixture"
        ),
        temperature_supported=False,
    ) if structured else None

    async def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": raw_answer}}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 1},
            },
        )

    monkeypatch.setattr(
        factory,
        "OpenAIChatClient",
        lambda **kwargs: OpenAIChatClient(
            **kwargs, request_parameters=parameters, transport=httpx.MockTransport(respond)
        ),
    )
    client = factory.create_chat_client(
        Settings(
            _env_file=None,
            openai_api_key="test",
            openai_base_url="https://fixture.invalid",
            chat_model="fixture",
            chat_enable_thinking=thinking,
        )
    )
    sink = MemorySink()
    try:
        call = RecordedCall(identity(), policy(), sink) if recorded else None
        assert await client.complete("prompt", call=call) == answer
        assert client.last_raw_response == raw_answer
        if structured:
            assert client.last_response_conversion.rule == "leading-think-json-v1"
    finally:
        await client.close()
    expected = {
        "model": "fixture",
        "messages": [{"role": "user", "content": "prompt"}],
        "max_tokens": 2000,
    }
    config = {
        "model": "fixture",
        "max_tokens": 2000,
        "temperature": None,
        "base_url": "https://fixture.invalid",
    }
    if structured:
        wire = {
            "max_completion_tokens": 2000,
            "reasoning_effort": "low",
            "response_format": {"type": "json_object"},
        }
        expected.pop("max_tokens")
        expected.update(wire)
        config.pop("max_tokens")
        config.update(wire=wire, contract=parameters.model_dump(mode="json"))
    config["response_adapter"] = RESPONSE_FORMAT_VERSION
    if thinking is not None:
        expected["enable_thinking"] = thinking
        config["enable_thinking"] = thinking
    assert requests == [expected]
    if recorded:
        assert sink.rows[0].input_sha256 == canonical_hash(expected)
        assert sink.rows[0].request_config_sha256 == canonical_hash(config)


@pytest.mark.asyncio
@pytest.mark.parametrize("content", [None, "", "   "])
async def test_empty_final_response_reports_budget_failure_without_retry(content):
    requests = []

    async def respond(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"finish_reason": "length", "message": {"content": content}}
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 2000},
            },
        )

    client = OpenAIChatClient("test", transport=httpx.MockTransport(respond))
    try:
        with pytest.raises(ResponseSchemaError, match="finish_reason=length"):
            await client.complete("prompt")
        assert len(requests) == 1
        assert client.last_usage["completion_tokens"] == 2000
    finally:
        await client.close()


def test_thinking_setting_loads_from_environment(monkeypatch):
    monkeypatch.setenv("CHAT_ENABLE_THINKING", "false")
    assert Settings(_env_file=None).chat_enable_thinking is False
