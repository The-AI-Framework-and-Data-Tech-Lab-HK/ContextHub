"""Reconcile saved MEME sends and checkpoints. Runs offline with the standard library."""

import argparse
from collections import defaultdict
from itertools import groupby
from operator import itemgetter
import json
from pathlib import Path

from storage import write_json

FIELDS = (
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "cached_input_tokens",
    "reasoning_tokens",
)


def records(path):
    # A killed writer can leave a partial final line. The wire file is atomic.
    return [
        json.loads(line)
        for line in path.read_bytes().splitlines(keepends=True)
        if line.endswith(b"\n")
    ]


def tool_errors(wire):
    """Identify tool errors delivered to a subsequent native agent turn."""
    errors = []
    for message in reversed(wire["request"].get("messages", [])):
        if message["role"] != "tool":
            break
        content = message["content"]
        if isinstance(content, str) and content.startswith("Error:"):
            errors.append(
                {"tool_call_id": message.get("tool_call_id"), "message": content}
            )
    return errors


def reconcile(folder, selected):
    rows = []
    for run in sorted((folder / "usage").iterdir()):
        if not (run / "started.jsonl").exists():
            continue
        starts = records(run / "started.jsonl")
        finished = (
            {r["send_id"]: r for r in records(run / "finished.jsonl")}
            if (run / "finished.jsonl").exists()
            else {}
        )
        ops = (
            {r["call_id"]: r for r in records(run / "operations.jsonl")}
            if (run / "operations.jsonl").exists()
            else {}
        )
        for start in starts:
            done = finished.pop(start["send_id"], None)
            if not done and "wire" in start:
                # A response can reach disk before its JSONL index is appended.
                entry = json.loads((run / start["wire"]).read_bytes())
                done = entry.get("receipt")
            row = (
                done
                if done
                else dict(start, usage={}, usage_status="unknown_after_interruption")
            )
            op = ops.get(row["call_id"])
            row["selected_run"] = run.name in selected
            row["accepted"] = op["accepted_send_id"] == row["send_id"] if op else None
            row["operation_error"] = op["error"] if op else None
            if "wire" in row:
                row["wire"] = str((run / row["wire"]).relative_to(folder))
                if not (folder / row["wire"]).is_file():
                    raise ValueError(f"Missing response archive for {row['send_id']}")
            if (
                done
                and row["system"] in ("md-flat", "llm-wiki")
                and row["requested_model"] in ("deepseek-flash", "deepseek-v4.1-flash")
            ):
                feedback = tool_errors(json.loads((folder / row["wire"]).read_bytes()))
                if feedback:
                    row["preceding_tool_errors"] = feedback
            rows.append(row)
        if finished:
            raise ValueError(f"Finished sends with no start in {run}")
    if len({r["send_id"] for r in rows}) != len(rows):
        raise ValueError(f"Duplicate send ID in {folder}")
    rows.sort(key=lambda row: row["started_at"])
    run_numbers = defaultdict(dict)
    previous = {}
    for row in rows:
        part = row["run_id"].partition("-")[0]
        numbers = run_numbers[part]
        row["run_part"] = part
        row["run_attempt"] = numbers.setdefault(row["run_id"], len(numbers) + 1)
        prior = previous.get(row["call_id"])
        row["retry_of_send_id"] = prior["send_id"] if prior else None
        row["retry_reason"] = None
        if prior:
            if prior.get("transport_error"):
                row["retry_reason"] = prior["transport_error"]
            elif prior.get("status_code", 0) >= 400:
                row["retry_reason"] = f"HTTP {prior['status_code']}"
            else:
                row["retry_reason"] = "previous application result rejected"
        if (prior is None) != (row["attempt_kind"] == "first"):
            raise ValueError(f"Inconsistent retry sequence for {row['call_id']}")
        previous[row["call_id"]] = row
    return rows


def totals(rows):
    # Return null when no call supplied a field, preserving true reported zeros.
    known, missing = {}, {}
    for field in FIELDS:
        values = [r["usage"].get(field) for r in rows]
        reported = [v for v in values if v is not None]
        known[field] = sum(reported) if reported else None
        missing[field] = len(values) - len(reported)
    return {
        "sends": len(rows),
        "known": known,
        "missing": missing,
        "request_seconds": round(sum(r.get("wall_seconds", 0) for r in rows), 6),
    }


def grouped(rows, key):
    return {
        name: totals(list(group)) for name, group in groupby(sorted(rows, key=key), key)
    }


def report_case(folder):
    agent = json.loads((folder / "agent.json").read_text())
    judge = json.loads((folder / "judge.json").read_text())
    rows = reconcile(folder, {agent["usage_run_id"], judge["usage_run_id"]})
    selected = [r for r in rows if r["selected_run"]]
    unused = [r for r in rows if not r["selected_run"]]
    accepted = [r for r in selected if r["accepted"]]
    by_question = defaultdict(list)
    for r in selected:
        if r.get("question_id"):
            by_question[r["question_id"]].append(r)

    def by_model(r):
        model = r.get("actual_model") or r["requested_model"]
        return f"{r['provider']}/{model}/{r['stage']}"

    by_stage = itemgetter("stage")
    by_kind = itemgetter("attempt_kind")
    before_entities = {
        next(iter(q["entity_values"])): q["question_id"]
        for q in judge["before_answers"]
    }
    questions = []
    system = folder.parent.name
    for phase in ("before", "after"):
        for i, q in enumerate(judge[f"{phase}_answers"]):
            qid = q["question_id"]
            if qid != f"{phase}:{i}":
                raise ValueError(f"Question identity mismatch: {qid}")
            task = q["task_type"].split(" (")[0]
            sends = by_question.pop(qid)
            used = [r for r in sends if r["accepted"]]
            stages = {r["stage"] for r in used}
            answer_stage = "retrieve_answer" if system == "llm-wiki" else "answer"
            if answer_stage not in stages or ("judge" in stages) != (task != "ER"):
                raise ValueError(
                    f"Unexpected stage coverage for {folder}/{qid}: {stages}"
                )
            official = None
            if phase == "after":
                official = (
                    q["pass_type"] == "real"
                    if task in ("Cas", "Del", "Abs")
                    else q["u_pass"]
                )
            item = {
                **q,
                "case": folder.name,
                "system": system,
                "phase": phase,
                "task": task,
                "official_item_pass": official,
                "judge_method": "llm"
                if task != "ER"
                else "local"
                if phase == "after"
                else "skipped",
                "all_sends": totals(sends),
                "accepted_sends": totals(used),
                "by_stage": grouped(sends, by_stage),
                "by_attempt_kind": grouped(sends, by_kind),
                "following_tool_error": totals(
                    [r for r in sends if r.get("preceding_tool_errors")]
                ),
                "by_provider_model_stage": grouped(sends, by_model),
                "send_ids": [r["send_id"] for r in sends],
            }
            if phase == "after" and task in ("Cas", "Abs", "Del"):
                item["paired_before_question_id"] = before_entities[
                    next(iter(q["entity_values"]))
                ]
            if task == "ER" and phase == "before":
                gold = next(iter(q["entity_values"].values()))
                item["local_er_diagnostic_pass"] = " ".join(
                    gold.lower().split()
                ) in " ".join(q["agent_answer"].lower().split())
            questions.append(item)
    if by_question:
        raise ValueError(f"Unmatched question IDs: {list(by_question)}")
    with (folder / "execution-attempts.jsonl").open("w") as output:
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_json(folder / "question-results.json", questions)
    summary = {
        "system": system,
        "case": folder.name,
        "passed": sum(q["official_item_pass"] is True for q in questions),
        "items": len(judge["after_answers"]),
        "phased_answers": len(questions),
        "all_sends": totals(rows),
        "selected_run": totals(selected),
        "accepted_selected": totals(accepted),
        "unused_runs": totals(unused),
        "by_attempt_kind": grouped(rows, by_kind),
        "selected_by_attempt_kind": grouped(selected, by_kind),
        "unused_by_attempt_kind": grouped(unused, by_kind),
        "unused_by_question": grouped(
            [r for r in unused if r.get("question_id")], itemgetter("question_id")
        ),
        "by_run": grouped(rows, itemgetter("run_id")),
        "following_tool_error": totals(
            [r for r in rows if r.get("preceding_tool_errors")]
        ),
        "by_stage": grouped(rows, by_stage),
        "by_provider_model_stage": grouped(rows, by_model),
        "by_session": grouped(
            [r for r in selected if "session_index" in r],
            lambda r: f"{r['session_index']:03}/{r['session_id']}",
        ),
        "shared": totals([r for r in selected if not r.get("question_id")]),
        "questions": totals([r for r in selected if r.get("question_id")]),
    }
    write_json(folder / "usage-summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "case_directories",
        nargs="+",
        type=Path,
        help="One or more completed SYSTEM/CASE directories",
    )
    for directory in parser.parse_args().case_directories:
        summary = report_case(directory)
        print(
            f"{directory}: {summary['all_sends']['sends']} sends, {summary['passed']}/{summary['items']} passed"
        )
