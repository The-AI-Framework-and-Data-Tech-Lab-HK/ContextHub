"""Application lifespan uses the real configured engine and closes its resources."""

import json
import os
from pathlib import Path

import httpx
import pytest
from contexthub.main import create_app, ApplicationDependencies
from contexthub.config import Settings
from contexthub.memory.factory import MemoryConfig
from contexthub.llm.base import NoOpEmbeddingClient
from contexthub_sdk import ContextHubClient, MemoryIngestRequest, MemoryContextRequest
from .conftest import CONFIG


def config_dict(tmp_path):
    value = json.loads(
        (
            Path(__file__).resolve().parents[2] / "examples/memory-config.json"
        ).read_text()
    )
    value["index"] = CONFIG["index"]
    value["embedding"].update(
        model=CONFIG["index"]["embedding_model"],
        dimensions=3,
        base_url="https://fixture.invalid/v1",
        response_archive_directory=str(tmp_path),
    )
    value["chat_base_url"] = "https://fixture.invalid/v1"
    value["chat_model"] = "fixture-chat"
    value["retry"] = value["embedding"]["retry"] = CONFIG["retry"]
    return value


def test_runtime_rejects_mismatched_index_and_implicit_jev_policy(tmp_path):
    data = config_dict(tmp_path)
    data["embedding"]["dimensions"] = 9
    with pytest.raises(ValueError, match="configurations differ"):
        MemoryConfig.model_validate(data)
    data = config_dict(tmp_path)
    assert MemoryConfig.model_validate(data).answer_selection_backend == "confirmed_evidence"
    del data["jev_retry"]
    with pytest.raises(ValueError, match="jev_retry"):
        MemoryConfig.model_validate(data)


@pytest.mark.asyncio
async def test_real_lifespan_sdk_and_cleanup(env, tmp_path, monkeypatch):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/embeddings"):
            assert request.headers["Authorization"] == "Bearer dotenv-embedding"
            inputs = json.loads(request.content)["input"]
            return httpx.Response(
                200,
                json={
                    "model": "fixture-embedding-v1",
                    "data": [
                        {"index": i, "embedding": [1.0, 0.0, 0.0]}
                        for i in range(len(inputs))
                    ],
                    "usage": {"prompt_tokens": 1, "total_tokens": 1},
                },
            )
        assert request.headers["Authorization"] == "Bearer dotenv-chat"
        return httpx.Response(
            200,
            json={
                "model": "fixture-chat",
                "choices": [{"message": {"content": '{"items":[]}'}}],
                "usage": {
                    "prompt_tokens": 1,
                    "completion_tokens": 1,
                    "total_tokens": 2,
                },
            },
        )

    class Chat:
        async def close(self):
            pass

    path = tmp_path / "config.json"
    path.write_text(json.dumps(config_dict(tmp_path)))
    dotenv = tmp_path / ".env"
    values = {
        "MEMORY_ENABLED": "true",
        "MEMORY_CONFIG_PATH": str(path),
        "MEMORY_CHAT_API_KEY": "dotenv-chat",
        "MEMORY_EMBEDDING_API_KEY": "dotenv-embedding",
        "TYPESAFE_API_KEY": "dotenv-jev",
    }
    for name in values:
        monkeypatch.delenv(name, raising=False)
    dotenv.write_text("".join(f"{name}={value}\n" for name, value in values.items()))
    app = create_app(
        Settings(
            _env_file=dotenv,
            api_key="fixture",
            database_url=os.environ["MEMORY_DATABASE_URL"],
            lifecycle_enabled=False,
            propagation_enabled=False,
        ),
        dependencies=ApplicationDependencies(
            embedding_factory=lambda settings: NoOpEmbeddingClient(),
            chat_factory=lambda settings: Chat(),
            memory_transport=httpx.MockTransport(handler),
        ),
    )
    async with app.router.lifespan_context(app):
        engine = app.state.memory_engine
        from contexthub.memory.confirmed_evidence.runtime import ConfirmedEvidenceContext
        assert isinstance(engine.contexts, ConfirmedEvidenceContext)
        assert engine.pipeline.retriever.groups is not None
        async with ContextHubClient(
            "http://local",
            "fixture",
            env.trace.tenant_id,
            "app",
            transport=httpx.ASGITransport(app=app),
        ) as client:
            receipt = await client.memory.ingest(
                MemoryIngestRequest(
                    namespace="chat",
                    sequence=1,
                    messages=[{"role": "user", "content": "hello"}],
                )
            )
            assert receipt.memory_refs == []
            result = await client.memory.context(
                MemoryContextRequest(namespace="chat", query="anything")
            )
            assert result.items == [] and result.sequence == 1
            assert result.status == "insufficient_positions"
    assert engine.store.pool._closed and engine.store.lease_pool._closed
    assert engine.pipeline.extractor.client._client.is_closed
    assert engine.pipeline.retriever.indexer.client._client.is_closed
    assert "/v1/chat/completions" in calls
    assert "/v1/embeddings" in calls
