"""Dispatch the official DeepSeek MEME-32k follow-up and save progress after every case."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import fcntl
from pathlib import Path
import subprocess
from threading import Lock

from report_usage import reconcile, totals
from run import DATA_SHA, HERE, SYSTEMS, load_cases, now
from storage import write_json
import json

TASKS = ("ER", "Agg", "Tr", "Del", "Cas", "Abs")
DEFAULT_PROJECT = "meme32k-deepseek-baselines"


def read(path):
    return json.loads(path.read_bytes())


def case_result(folder, episode):
    rows = read(folder / "question-results.json")
    expected = [
        (f"{phase}:{i}", q)
        for phase in ("before", "after")
        for i, q in enumerate(episode[f"{phase}_questions"]["questions"])
    ]
    assert len(rows) == len(expected), folder
    counts, passed = Counter(), Counter()
    for row, (qid, gold) in zip(rows, expected, strict=True):
        assert row["question_id"] == qid and row["question"] == gold["question"], folder
        assert (
            row["entity_values"] == gold["entity_values"]
            and row["agent_answer"].strip()
        ), folder
        if row["official_item_pass"] is not None:
            counts[row["task"]] += 1
            passed[row["task"]] += row["official_item_pass"]
    usage = read(folder / "usage-summary.json")
    assert usage["passed"] == sum(passed.values()) and usage["items"] == sum(
        counts.values()
    ), folder
    return {"items": dict(counts), "passed": dict(passed), "usage": usage}


def aggregate(results):
    items, passed, sends = Counter(), Counter(), Counter()
    known, missing = {}, {}
    for row in results:
        items.update(row["items"])
        passed.update(row["passed"])
        usage = row["usage"]
        for stage in ("all_sends", "selected_run", "unused_runs"):
            sends[stage] += usage[stage]["sends"]
            known.setdefault(stage, Counter()).update(
                {k: v for k, v in usage[stage]["known"].items() if v is not None}
            )
            missing.setdefault(stage, Counter()).update(usage[stage]["missing"])
    return {
        "cases": len(results),
        "items": sum(items.values()),
        "passed": sum(passed.values()),
        "macro": sum(passed[t] / items[t] for t in TASKS) / len(TASKS)
        if all(items[t] for t in TASKS)
        else None,
        "tasks": {t: {"passed": passed[t], "items": items[t]} for t in TASKS},
        "sends": dict(sends),
        "known_usage": known,
        "missing_usage": missing,
    }


def run_batch(args):
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    data = load_cases(args.data, None)
    eligible = [c for c in data if c != "pl_001"]
    assert len(eligible) == 99
    spec = {
        "data_sha256": DATA_SHA,
        "episodes": eligible,
        "systems": list(SYSTEMS),
        "memory_provider": "DeepSeek official",
        "memory_model": "deepseek-flash",
        "memory_version": "DeepSeek-V4.1-Flash-1017",
        "reasoning_effort": "low",
        "prior_case": str(args.prior.resolve()),
        "new_case_runs": len(eligible) * len(SYSTEMS),
    }
    path = root / "batch.json"
    state = read(path) if path.exists() else {"started_hkt": now(), "protocol": spec}
    if state["protocol"] != spec:
        raise ValueError("The output root belongs to a different experiment.")
    write_json(path, state)
    selected = {s: {} for s in SYSTEMS}
    failures = {s: {} for s in SYSTEMS}
    mutex = Lock()

    def refresh():
        overview = {
            "started_hkt": state["started_hkt"],
            "updated_hkt": now(),
            "systems": {},
        }
        lines = [
            "# MEME-32k official DeepSeek baseline follow-up",
            "",
            f"Started {overview['started_hkt']}. Updated {overview['updated_hkt']}. All times are Hong Kong time.",
            "",
            "Each baseline has 99 fresh episodes under DeepSeek V4.1 Flash. The prior pl_001 is kept with its original audit artifacts. Graphiti uses the native Responses schema. Answer, judge and embedding routes follow the metered single-case protocol.",
            "",
            "| Baseline | Verified fresh cases | Official items passed | Known selected tokens | Known unused tokens | Combined accuracy |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for system, cases in selected.items():
            row = aggregate(list(cases.values()))
            result = {
                "fresh": row,
                "cases": list(cases),
                "incomplete": failures[system],
            }
            tokens = row["known_usage"].get("selected_run", {}).get("total_tokens", 0)
            unused = row["known_usage"].get("unused_runs", {}).get("total_tokens", 0)
            combined_text = "—"
            if len(cases) == len(eligible):
                prior = case_result(args.prior / system / "pl_001", data["pl_001"])
                combined = aggregate([prior, *cases.values()])
                assert row["items"] == 687 and combined["items"] == 694
                result["combined"] = combined
                combined_text = f"{combined['passed']}/694"
            overview["systems"][system] = result
            lines.append(
                f"| {system} | {len(cases)}/99 | {row['passed']}/{row['items']} | {tokens:,} | {unused:,} | {combined_text} |"
            )
        lines += [
            "",
            "Selected token totals include failed requests inside the selected trajectory when the provider supplied usage. Entire unused trajectories are counted separately. Missing usage stays unknown.",
            "",
        ]
        for system, cases in selected.items():
            lines.extend([f"## {system}", ""])
            for case in sorted(cases):
                lines.append(
                    f"- {case} · [questions]({system}/{case}/question-results.json) · [usage]({system}/{case}/usage-summary.json) · [requests]({system}/{case}/execution-attempts.jsonl)"
                )
            for case, failure in sorted(failures[system].items()):
                lines.append(
                    f"- {case} incomplete after {failure['attempts']} dispatches · [attempt record]({system}/{case}/dispatch.json)"
                )
            lines.append("")
        write_json(root / "progress.json", overview)
        tmp = root / "report.tmp"
        tmp.write_text("\n".join(lines), encoding="utf-8")
        tmp.replace(root / "report.md")
        if args.index:
            register(args.index, root, overview)

    def work(system, cases, project):
        env = system if system in ("mem0", "graphiti") else "files"
        # One pass over new work followed by one pass over failed episodes.
        for pending in (cases, None):
            if pending is None:
                pending = [c for c in cases if c not in selected[system]]
            for case in pending:
                folder = root / system / case
                folder.mkdir(parents=True, exist_ok=True)
                dispatch_path = folder / "dispatch.json"
                dispatch = (
                    read(dispatch_path) if dispatch_path.exists() else {"attempts": []}
                )
                if (folder / "usage-summary.json").exists():
                    with mutex:
                        selected[system][case] = case_result(folder, data[case])
                        failures[system].pop(case, None)
                        refresh()
                    continue
                if len(dispatch["attempts"]) >= args.attempts:
                    continue
                command = [
                    str(args.envs.resolve() / env / "bin/python"),
                    "-u",
                    str(HERE / "run.py"),
                    system,
                    "--case",
                    case,
                    "--isolated-case",
                    "--memory-provider",
                    "deepseek",
                    "--data",
                    str(args.data.resolve()),
                    "--meme",
                    str(args.meme.resolve()),
                    "--output",
                    str(root),
                    "--providers",
                    str(args.providers.resolve()),
                ]
                if project:
                    command.extend(("--graphiti-project", project))
                entry = {"started_hkt": now(), "graphiti_project": project}
                dispatch["attempts"].append(entry)
                write_json(dispatch_path, dispatch)
                with (folder / "run.log").open("a") as stream:
                    entry["exit_code"] = subprocess.run(
                        command, stdout=stream, stderr=subprocess.STDOUT
                    ).returncode
                entry["finished_hkt"] = now()
                write_json(dispatch_path, dispatch)
                with mutex:
                    if not entry["exit_code"]:
                        selected[system][case] = case_result(folder, data[case])
                        failures[system].pop(case, None)
                    else:
                        archived = (
                            reconcile(folder, set())
                            if (folder / "usage").exists()
                            else []
                        )
                        failures[system][case] = {
                            "attempts": len(dispatch["attempts"]),
                            "usage": totals(archived),
                        }
                    refresh()
                    print(
                        f"{now()} {system} {case} exit={entry['exit_code']} verified={len(selected[system])}/99",
                        flush=True,
                    )
                if (
                    entry["exit_code"]
                    and archived
                    and archived[-1].get("status_code") in (401, 402, 403)
                ):
                    print(f"{system} {case} needs provider review", flush=True)
                    return

    with (root / ".batch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for system in SYSTEMS:
            for case in eligible:
                folder = root / system / case
                if (folder / "usage-summary.json").exists():
                    selected[system][case] = case_result(folder, data[case])
                elif (folder / "dispatch.json").exists():
                    attempts = read(folder / "dispatch.json")["attempts"]
                    archived = (
                        reconcile(folder, set()) if (folder / "usage").exists() else []
                    )
                    failures[system][case] = {
                        "attempts": len(attempts),
                        "usage": totals(archived),
                    }
        refresh()
        jobs = []
        for system in SYSTEMS:
            projects = (
                args.graphiti_projects
                if system == "graphiti"
                else [None] * args.workers
            )
            for i, project in enumerate(projects):
                jobs.append((system, eligible[i :: len(projects)], project))
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            for f in as_completed([pool.submit(work, *job) for job in jobs]):
                f.result()
        refresh()
    return all(len(cases) == len(eligible) for cases in selected.values())


def register(index, root, overview):
    for system, result in overview["systems"].items():
        if "combined" not in result:
            continue
        marker = f"<!-- {root.name}/{system} complete -->"
        if marker in index.read_text():
            continue
        combined = result["combined"]
        last = max(
            (root / system / c / "judge.json").stat().st_mtime for c in result["cases"]
        )
        end = datetime.fromtimestamp(
            last, datetime.fromisoformat(overview["started_hkt"]).tzinfo
        )
        elapsed = (
            end - datetime.fromisoformat(overview["started_hkt"])
        ).total_seconds() / 3600
        link = f"../../outputs/{root.name}/report.md"
        with index.open("a") as stream:
            stream.write(
                f"\n{marker}\n## {system} with official DeepSeek V4.1 Flash\n\n"
                f"Verified 100 MEME-32k episodes using the metered pl_001 and 99 fresh episodes. "
                f"The follow-up ran {overview['started_hkt']} through {end.isoformat(timespec='seconds')} Hong Kong time "
                f"({elapsed:.2f} elapsed hours), including memory construction, before/after answers and judging. "
                f"The fresh cohort scored {result['fresh']['passed']}/687. The combined result scored "
                f"{combined['passed']}/694 ({combined['passed'] / 694:.2%}), with a six-task mean of {combined['macro']:.2%}. "
                f"Cas, Del and Abs use paired passes. [Report and request ledgers]({link}).\n"
            )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "meme", "envs", "output", "providers", "prior"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--index", type=Path)
    p.add_argument("--workers", type=int, default=1, choices=range(1, 5))
    p.add_argument("--graphiti-projects", nargs="+", default=[DEFAULT_PROJECT])
    p.add_argument("--attempts", type=int, default=2, choices=(1, 2))
    args = p.parse_args()
    if len(set(args.graphiti_projects)) != len(args.graphiti_projects):
        p.error("Each Graphiti worker needs its own Compose project")
    raise SystemExit(not run_batch(args))


if __name__ == "__main__":
    main()
