"""Transport and request-keyed receipts for the experiment endpoints."""

import asyncio
import json
import httpx
from contexthub.llm.jev_client import JevClient
from contexthub.memory.confirmed_evidence.policy import digest


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False) + "\n")
    tmp.replace(path)


async def post(client, url, headers, body):
    for attempt in range(5):
        try:
            res = await client.post(url, headers=headers, json=body)
            if (
                res.status_code == 400
                and res.json().get("detail", {}).get("error_type") == "max_tokens_exceeded"
            ):
                raise OverflowError("Jev full-state token limit")
            res.raise_for_status()
            return res.json(), res.headers.get("x-request-id")
        except (httpx.HTTPStatusError, httpx.TransportError) as exc:
            if (
                attempt == 4
                or isinstance(exc, httpx.HTTPStatusError)
                and exc.response.status_code not in {408, 429, 500, 502, 503, 504}
            ):
                raise
            await asyncio.sleep(2**attempt)


async def cached(client, url, headers, body, path, model):
    key = digest(body)
    if not path.exists():
        raw, rid = await post(client, url, headers, body)
        assert raw["model"] == model
        if "questions" in body:
            JevClient._answers(raw, body["questions"])
        else:
            assert raw["choices"][0]["finish_reason"] == "stop"
        save(path, dict(key=key, request_id=rid, response=raw))
    saved = read(path)
    assert saved["key"] == key and saved["response"]["model"] == model
    return saved
