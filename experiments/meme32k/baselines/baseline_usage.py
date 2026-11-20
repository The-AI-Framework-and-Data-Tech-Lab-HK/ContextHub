"""Record actual provider sends for the pinned OpenAI SDK and MEME adapters."""

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps
import hashlib
import json
import os
import threading
from time import monotonic
from uuid import uuid4

from openai._base_client import AsyncAPIClient, SyncAPIClient

from storage import write_json

# One agent operates on one session/question at a time. Mem0 also uses worker
# threads that do not copy contextvars. Concurrent judges have their own scope.
_work = {}
_judge_work = ContextVar("judge_work", default=None)
_operation = ContextVar("operation", default=None)
_lock = threading.Lock()


def start_run(folder, system, case, part):
    global _directory, _run
    _directory = folder / "usage" / f"{part}-{uuid4().hex}"
    _directory.mkdir(parents=True)
    (_directory / "wire").mkdir()
    _run = {"run_id": _directory.name, "system": system, "case": case}
    set_work("setup")
    return _directory.name


def set_work(stage, **identity):
    global _work
    _work = {"stage": stage, **identity}


def append_event(name, row):
    with _lock, (_directory / name).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def checkpoint(kind, value):
    append_event(
        "checkpoints.jsonl",
        {**_run, **(_judge_work.get() or _work), "kind": kind, "value": value},
    )


@contextmanager
def logical_operation(name):
    state = {"call_id": uuid4().hex, "operation": name, "application_attempt": 0}
    token = _operation.set(state)
    error = None
    try:
        yield state
    except BaseException as exc:
        error = type(exc).__name__
        raise
    finally:
        _operation.reset(token)
        if state["application_attempt"]:
            append_event(
                "operations.jsonl",
                {
                    "call_id": state["call_id"],
                    "error": error,
                    "accepted_send_id": None if error else state.get("last_send_id"),
                },
            )


def judge_question(key, fn):
    phase, index = key
    token = _judge_work.set(
        {"stage": "judge", "phase": phase, "question_id": f"{phase}:{index}"}
    )
    try:
        with logical_operation("official_judge"):
            result = fn()
            checkpoint("judgment", result)
            return result
    finally:
        _judge_work.reset(token)


def normalize(raw):
    def first(*values):
        return next((v for v in values if v is not None), None)

    inp = raw.get("input_tokens_details") or raw.get("prompt_tokens_details") or {}
    out = raw.get("output_tokens_details") or raw.get("completion_tokens_details") or {}
    return {
        "input_tokens": first(raw.get("input_tokens"), raw.get("prompt_tokens")),
        "output_tokens": first(raw.get("output_tokens"), raw.get("completion_tokens")),
        "total_tokens": raw.get("total_tokens"),
        "cached_input_tokens": first(
            inp.get("cached_tokens"), raw.get("prompt_cache_hit_tokens")
        ),
        "reasoning_tokens": out.get("reasoning_tokens"),
    }


@contextmanager
def record_send(request):
    logical = _operation.get()
    send_id = uuid4().hex
    logical["last_send_id"] = send_id
    body = json.loads(request.content)
    work = _judge_work.get() or _work
    host = request.url.host
    stage = work["stage"]
    if stage == "question":
        if request.url.path.endswith("/embeddings"):
            stage = "query_embedding"
        elif body.get("model") == "gpt-4.1-mini":
            stage = "answer"
        else:
            stage = "retrieve_answer" if _run["system"] == "llm-wiki" else "retrieve"
    sdk_retry = int(request.headers["x-stainless-retry-count"])
    app_try = logical["application_attempt"]
    row = {
        **_run,
        **work,
        "stage": stage,
        "provider": host,
        "endpoint": request.url.path,
        "requested_model": body.get("model"),
        "call_id": logical["call_id"],
        "operation": logical["operation"],
        "send_id": send_id,
        "application_attempt": app_try,
        "sdk_attempt": sdk_retry + 1,
        "attempt_kind": "sdk_retry"
        if sdk_retry
        else "application_retry"
        if app_try > 1
        else "first",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "input_sha256": hashlib.sha256(request.content).hexdigest(),
        "wire": f"wire/{send_id}.json",
    }
    started = monotonic()
    archive = {"request": body}
    response_holder = []
    wire_path = _directory / row["wire"]
    write_json(wire_path, archive, indent=None)
    append_event("started.jsonl", row)
    try:
        yield response_holder
    except BaseException as exc:
        row["transport_error"] = type(exc).__name__
        raise
    finally:
        row["wall_seconds"] = monotonic() - started
        row["finished_at"] = datetime.now(timezone.utc).isoformat()
        data = {}
        if response_holder:
            response = response_holder[0]
            row["status_code"] = response.status_code
            row["request_id"] = response.headers.get("x-request-id")
            try:
                document = response.json()
            except ValueError:
                document = response.text
            archive["response"] = document
            if isinstance(document, dict):
                data = document
        row["actual_model"] = data.get("model")
        row["response_id"] = data.get("id")
        raw = data.get("usage") or {}
        row["usage"] = normalize(raw)
        row["usage_status"] = (
            "missing"
            if not raw
            else "input_only"
            if row["usage"]["output_tokens"] is None
            else "reported"
        )
        archive["receipt"] = row
        write_json(wire_path, archive, indent=None)
        append_event("finished.jsonl", row)


def install():
    """Observe all SDK clients, including those created inside third-party packages."""
    sync_request, async_request = SyncAPIClient.request, AsyncAPIClient.request
    sync_send, async_send = SyncAPIClient._send_request, AsyncAPIClient._send_request

    @contextmanager
    def sdk_operation():
        scope = _operation.get()
        if scope is None:
            with logical_operation("sdk_request") as scope:
                scope["application_attempt"] = 1
                yield
        else:
            scope["application_attempt"] += 1
            yield

    @wraps(sync_request)
    def request(self, *args, **kwargs):
        with sdk_operation():
            return sync_request(self, *args, **kwargs)

    @wraps(async_request)
    async def arequest(self, *args, **kwargs):
        with sdk_operation():
            return await async_request(self, *args, **kwargs)

    @wraps(sync_send)
    def send(self, request, **kwargs):
        with record_send(request) as result:
            response = sync_send(self, request, **kwargs)
            response.read()
            result.append(response)
            return response

    @wraps(async_send)
    async def asend(self, request, **kwargs):
        with record_send(request) as result:
            response = await async_send(self, request, **kwargs)
            await response.aread()
            result.append(response)
            return response

    SyncAPIClient.request, AsyncAPIClient.request = request, arequest
    SyncAPIClient._send_request, AsyncAPIClient._send_request = send, asend
