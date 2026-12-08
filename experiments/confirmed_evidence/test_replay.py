"""Offline regressions for the scored packet and the December 7 overflow policy."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import policy
from .run_panel import run_panel
from .selector import select_question
from .transport import read

EXAMPLE = Path(__file__).with_name("example")
NAME = "q057.json"


class SharedPolicyTests(unittest.IsolatedAsyncioTestCase):
    async def test_shopops_packet_and_reader_request(self):
        with (
            TemporaryDirectory() as directory,
            patch(
                "httpx.AsyncClient.send",
                side_effect=AssertionError("offline replay attempted HTTP"),
            ),
        ):
            out = Path(directory)
            records = await run_panel(EXAMPLE, out, verify=True)
            self.assertEqual(records[0]["route"], "strict")
            self.assertEqual(read(out / "confirmed" / NAME), read(EXAMPLE / "confirmed" / NAME))

    async def test_both_overflow_routes_carry_state_into_review_and_reader(self):
        inputs = read(EXAMPLE / "rank-inputs" / NAME)
        atoms = read(EXAMPLE / "atoms.json")
        ranking = read(EXAMPLE / "rank-jev" / NAME)["response"]["answers"]
        ref = next(
            r
            for slot in read(EXAMPLE / "initial" / NAME)["slots"]
            for r in slot
            if not r.startswith("raw:")
        )
        label = next(k for k, v in inputs["refs"].items() if v == ref)
        annotations = [{"status": "stale", "fact": "regression example"}]
        inputs["body"]["state"]["memory_overrides"].setdefault(label, {})[
            "affected_fact_states"
        ] = annotations
        for route in ("initial_budget_overflow", "rank_input_overflow"):
            with self.subTest(route=route):
                cap = read(EXAMPLE / "caps" / NAME)
                cap["cap"] = 0
                calls = []

                async def ask(stage, body):
                    calls.append(stage)
                    if stage == "strict_rank" and route == "rank_input_overflow":
                        raise OverflowError("Jev full-state token limit")
                    if stage.endswith("rank"):
                        return {k: ranking[k] for k in body["questions"]}
                    current = body["state"]["current"]
                    self.assertTrue(
                        any(r.get("affected_fact_states") == annotations for r in current.values())
                    )
                    return {
                        k: {"choice": "ordinary" if k in current else "skip"}
                        for k in body["questions"]
                    }

                selected = await select_question(
                    policy, policy.pack_unseen, inputs, atoms, cap, ask
                )
                self.assertEqual(selected["route"], route)
                self.assertEqual(calls, ["strict_rank", "memory_rank", "memory_review"])
                self.assertTrue(
                    all(not r.startswith("raw:") for r in selected["candidates"]["refs"].values())
                )
                self.assertEqual(len(selected["packet"]["slots"]), 15)
                self.assertIn(
                    "affected_fact_states: " + json.dumps(annotations),
                    selected["packet"]["request"]["messages"][0]["content"],
                )
