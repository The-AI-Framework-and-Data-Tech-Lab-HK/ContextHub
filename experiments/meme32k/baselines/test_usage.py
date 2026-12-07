"""Offline regression check for nested retries and simultaneous MEME judge checks."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import httpx
from openai import AsyncOpenAI, OpenAI
from openai._base_client import AsyncAPIClient, SyncAPIClient

import baseline_usage
from report_usage import reconcile, report_case, totals


class RetryAccountingTest(unittest.TestCase):
    def test_shared_openlux_host_preserves_question_stages(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for system, model, stage in [
                ("md-flat", "deepseek-v4.1-flash", "retrieve"),
                ("md-flat", "gpt-4.1-mini", "answer"),
                ("llm-wiki", "deepseek-v4.1-flash", "retrieve_answer"),
            ]:
                run = baseline_usage.start_run(folder, system, "pl_002", "agent")
                baseline_usage.set_work("question", question_id="after:0")
                request = httpx.Request(
                    "POST",
                    "https://api.openlux.ai/v1/chat/completions",
                    headers={"x-stainless-retry-count": "0"},
                    json={"model": model},
                )
                with baseline_usage.logical_operation("test") as state:
                    state["application_attempt"] = 1
                    with baseline_usage.record_send(request) as result:
                        result.append(
                            httpx.Response(
                                200, json={"model": model, "usage": {"total_tokens": 5}}
                            )
                        )
                record = json.loads(
                    (folder / "usage" / run / "finished.jsonl").read_text()
                )
                self.assertEqual(
                    (record["stage"], record["requested_model"]), (stage, model)
                )

    def test_interruption_recovers_atomic_wire_receipt(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            run = baseline_usage.start_run(folder, "md-flat", "pl_002", "agent")
            baseline_usage.set_work("question", question_id="after:0")
            request = httpx.Request(
                "POST",
                "https://api.deepseek.com/chat/completions",
                headers={"x-stainless-retry-count": "0"},
                json={"model": "deepseek-flash"},
            )
            run_dir = folder / "usage" / run
            with baseline_usage.logical_operation("test") as state:
                state["application_attempt"] = 1
                with baseline_usage.record_send(request) as result:
                    start = json.loads((run_dir / "started.jsonl").read_text())
                    wire = run_dir / start["wire"]
                    self.assertEqual(
                        json.loads(wire.read_text())["request"],
                        {"model": "deepseek-flash"},
                    )
                    self.assertEqual(
                        reconcile(folder, set())[0]["usage_status"],
                        "unknown_after_interruption",
                    )
                    (folder / "agent.json").write_text(
                        json.dumps({"usage_run_id": "agent-completed"})
                    )
                    (folder / "judge.json").write_text(
                        json.dumps(
                            {
                                "usage_run_id": "judge-completed",
                                "before_answers": [],
                                "after_answers": [],
                            }
                        )
                    )
                    summary = report_case(folder)
                    self.assertEqual(
                        summary["unused_runs"]["missing"]["total_tokens"], 1
                    )
                    self.assertIn(
                        "api.deepseek.com/deepseek-flash/retrieve",
                        summary["by_provider_model_stage"],
                    )
                    result.append(
                        httpx.Response(
                            200,
                            json={
                                "model": "deepseek-flash",
                                "usage": {"total_tokens": 11},
                            },
                        )
                    )
            (run_dir / "finished.jsonl").write_bytes(b'{"send_id":')
            (recovered,) = reconcile(folder, {run})
            self.assertEqual(recovered["usage"]["total_tokens"], 11)
            self.assertEqual(recovered["status_code"], 200)
            self.assertTrue(recovered["selected_run"])
            self.assertTrue(recovered["accepted"])

    def test_judge_rejection_sdk_retry_and_async_embedding(self):
        attempts = iter([429, "bad json", "{}"])

        def respond(request):
            body = json.loads(request.content)
            if "messages" in body:
                reply = (
                    next(attempts)
                    if body["messages"][0]["content"] == "before"
                    else "{}"
                )
                if reply == 429:
                    return httpx.Response(429, json={"error": "rate limited"})
                return httpx.Response(
                    200,
                    json={
                        "choices": [
                            {"message": {"role": "assistant", "content": reply}}
                        ],
                        "usage": {
                            "prompt_tokens": 3,
                            "completion_tokens": 1,
                            "total_tokens": 4,
                        },
                    },
                )
            return httpx.Response(
                200,
                json={
                    "model": "embedding",
                    "data": [{"embedding": [0.1], "index": 0}],
                    "usage": {"prompt_tokens": 2, "total_tokens": 2},
                },
            )

        transport = httpx.MockTransport(respond)
        with TemporaryDirectory() as tmp:
            for cls in (SyncAPIClient, AsyncAPIClient):
                for attr in ("request", "_send_request"):
                    self.enterContext(patch.object(cls, attr, getattr(cls, attr)))
            folder = Path(tmp)
            run_id = baseline_usage.start_run(folder, "graphiti", "pl_001", "judge")
            baseline_usage.install()

            with OpenAI(
                api_key="test-only", http_client=httpx.Client(transport=transport)
            ) as client:

                def check(phase):
                    def ask():
                        for _ in range(2):
                            reply = client.chat.completions.create(
                                model="judge",
                                messages=[{"role": "user", "content": phase}],
                            )
                            try:
                                return json.loads(reply.choices[0].message.content)
                            except ValueError:
                                continue
                        self.fail("Both judgments failed")

                    return baseline_usage.judge_question((phase, 0), ask)

                with ThreadPoolExecutor(max_workers=2) as pool:
                    self.assertEqual(
                        list(pool.map(check, ["before", "after"])), [{}, {}]
                    )

            baseline_usage.set_work("question", question_id="after:1")

            async def embed():
                async with AsyncOpenAI(
                    api_key="test-only",
                    http_client=httpx.AsyncClient(transport=transport),
                ) as client:
                    await client.embeddings.create(model="embedding", input="hello")

            asyncio.run(embed())
            rows = reconcile(folder, {run_id})
            before = [r for r in rows if r["question_id"] == "before:0"]
            self.assertEqual(
                [r["attempt_kind"] for r in before],
                ["first", "sdk_retry", "application_retry"],
            )
            self.assertEqual([r["accepted"] for r in before], [False, False, True])
            self.assertEqual(
                [r["retry_of_send_id"] for r in before],
                [None, before[0]["send_id"], before[1]["send_id"]],
            )
            self.assertEqual(len({r["call_id"] for r in before}), 1)
            self.assertEqual(rows[-1]["stage"], "query_embedding")
            self.assertEqual(totals(rows)["missing"]["output_tokens"], 2)
            self.assertEqual(totals(rows)["known"]["total_tokens"], 14)
            self.assertTrue(
                all("test-only" not in (folder / r["wire"]).read_text() for r in rows)
            )


if __name__ == "__main__":
    unittest.main()
