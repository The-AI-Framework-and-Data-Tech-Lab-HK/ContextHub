"""Answer selected requests and apply the benchmark's own scorer. Replay is the default."""

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

import httpx

from .meme_score import Responses, item_pass, output_text, request_body, score_meme
from .policy import digest
from .release import MEME_DATA_SHA256
from .transport import cached, read, save


def packets(run, phase, expected):
    directory = run / phase / "selected"
    rows = read(directory / "ranking-manifest.json")
    if len(rows) != len(expected) or {r["id"] for r in rows} != expected:
        raise ValueError(f"Selection manifest does not match the questions for {phase}")
    for row in rows:
        if row["status"] in {"insufficient_positions", "jev_input_overflow"}:
            continue
        if row["status"] != "confirmed":
            raise ValueError(f"Unknown delivery status: {row['status']}")
        packet = read(directory / "confirmed" / (row["id"] + ".json"))
        if digest(packet["request"]) != packet["key"] or row["key"] != packet["key"]:
            raise ValueError("Reader request differs from selection manifest")
        yield row["id"], packet


def evaluate_meme(args, run, dest, headers):
    if hashlib.sha256(args.data.read_bytes()).hexdigest() != MEME_DATA_SHA256:
        raise ValueError("Incorrect MEME dataset")
    (episode,) = [e for e in read(args.data) if e["episode_id"] == run["case"]]
    # Validate the official code and prompts before any billable answers.
    from integrations.memebench.memory_research.official import load_official

    load_official(args.official_judge)
    raw = {"episode_id": episode["episode_id"], "root": episode["root"]}
    with httpx.Client(headers=headers, timeout=180) as client:
        api = Responses(client, args.live)
        for phase in ("before", "after"):
            questions = episode[phase + "_questions"]["questions"]
            answers = []
            for key, packet in packets(
                args.run, phase, {f"q{i:03}" for i in range(len(questions))}
            ):
                index = int(key[1:])
                question = questions[index]
                qid = f"{phase}:{index}"
                messages = packet["request"]["messages"]
                if not messages[0]["content"].endswith("Question: " + question["question"]):
                    raise ValueError(f"Unexpected question in {qid}")
                response = api.send(
                    dest / "wire" / qid, "answer", request_body(messages, "none")
                )
                answers.append(
                    dict(question, question_id=qid, agent_answer=output_text(response), error=None)
                )
            raw[phase + "_answers"] = answers
        save(dest / "scoring-input.json", raw)
        scored = score_meme(api, dest, raw, args.official_judge)
    return {
        "passed": sum(item_pass(row) for row in scored["after_answers"]),
        "items": len(episode["after_questions"]["questions"]),
    }


async def evaluate_memderive(args, run, dest, headers):
    from .memderive_score import measure
    from .release import check_deriveval, check_world_file

    check_deriveval()
    world = args.data.name
    if run["case"] != world + "-confirmed-20261204":
        raise ValueError("Run and evaluation world differ")
    check_world_file(args.data, "queries.jsonl")
    queries = [json.loads(line) for line in (args.data / "queries.jsonl").read_text().splitlines()]
    keys = {q["query_id"] for q in queries}
    predicted = {}
    async with httpx.AsyncClient(timeout=150) as client:
        for key, packet in packets(args.run, world, keys):
            receipt = dest / "answers" / (key + ".json")
            if not args.live and not receipt.exists():
                raise FileNotFoundError(f"Missing answer receipt for {key}")
            response = await cached(
                client,
                "https://api.openai.com/v1/chat/completions",
                headers,
                packet["request"],
                receipt,
                "gpt-5.6-sol",
            )
            predicted[key] = (packet, response)
    save(dest / "prediction-manifest.json", {k: p["key"] for k, (p, _) in predicted.items()})
    check_world_file(args.data, "gold.json")
    gold = read(args.data / "gold.json")
    if len(gold) != len(keys) or {row["query_id"] for row in gold} != keys:
        raise ValueError("Gold and public question IDs differ")
    scores = [
        dict(id=g["query_id"], **measure(g, *predicted[g["query_id"]]))
        if g["query_id"] in predicted
        else dict(id=g["query_id"], correct=0, joint=0)
        for g in gold
    ]
    save(dest / "scores.json", scores)
    return {
        "correct": sum(r["correct"] for r in scores),
        "joint": sum(r["joint"] for r in scores),
        "items": len(scores),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--official-judge", type=Path, help="Pinned official judge.py for MEME")
    parser.add_argument(
        "--live", action="store_true", help="Allow metered requests for missing receipts"
    )
    args = parser.parse_args()
    run = read(args.run / "run.json")
    dest = args.run / "evaluation"
    headers = {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]} if args.live else {}
    if run["benchmark"] == "meme":
        if not args.official_judge:
            parser.error("--official-judge is required for MEME")
        summary = evaluate_meme(args, run, dest, headers)
    elif run["benchmark"] == "memderive":
        summary = asyncio.run(evaluate_memderive(args, run, dest, headers))
    else:
        parser.error("Unknown benchmark in run.json")
    save(dest / "summary.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
