"""Run a MEME Table 2 baseline with a DeepSeek internal LLM. See README.md."""

import argparse
from collections import Counter
from datetime import datetime
import fcntl
import hashlib
from importlib import metadata
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic
from zoneinfo import ZoneInfo

from storage import write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MEME = "0271ad85389a963cbc4892a36391f868ba4d18d1"
WIKI = "54eddd709e83d3be244e9c56c9fc3a6cf375d534"
DATA_SHA = "a88d28374a002b3e5b1683fb7201d06a1ce739d2ebf94c971c37bb65cf6ebdd3"
SYSTEMS = {
    "md-flat": "md_file",
    "llm-wiki": "karpathy",
    "mem0": "mem0",
    "graphiti": "graphiti",
}
ANSWER = "gpt-4.1-mini"
JUDGE = "gpt-4o"
URLS = {
    "deepseek": "https://api.deepseek.com",
    "openlux": "https://api.openlux.ai/v1",
    "openai": "https://api.openai.com/v1",
}


def git(repo, *cmd):
    return subprocess.check_output(["git", "-C", repo, *cmd])


def check_source(repo, commit, patch):
    if git(repo, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError(f"Unexpected revision of {repo}. Run setup.sh.")
    expected = (HERE / patch).read_bytes()
    if patch == "meme.patch":
        expected += (HERE / "accounting.patch").read_bytes()
    if (
        git(
            repo,
            "-c",
            "core.abbrev=7",
            "-c",
            "diff.suppressBlankEmpty=true",
            "diff",
            "--no-color",
            "--no-ext-diff",
            "HEAD",
            "--",
            "scripts" if patch == "wiki.patch" else "code",
        )
        != expected
    ):
        raise ValueError(
            f"Expected the source changes in {patch}. Run setup.sh in a fresh checkout."
        )


def now():
    return datetime.now(ZoneInfo("Asia/Hong_Kong")).isoformat(timespec="seconds")


def configure_keys(system, path, memory_provider):
    needed = ["openlux"]
    if memory_provider != "openlux":
        needed.append(memory_provider)
    if system in ("mem0", "graphiti"):
        needed.append("openai")
    targets = json.loads(path.read_text())["targets"] if path else []
    for name in needed:
        key_var = f"{name.upper()}_API_KEY"
        if path:
            match = next((t for t in targets if t["label"] == name), None)
            if (
                not match
                or match["base_url"].rstrip("/") != URLS[name]
                or not match.get("api_key")
            ):
                raise ValueError(f"Expected a {name} target at {URLS[name]} in {path}")
            os.environ[key_var] = match["api_key"]
        elif not os.environ.get(key_var):
            raise ValueError(f"Set {key_var} or pass --providers.")
    # Only upstream embedding clients use the default OpenAI endpoint.
    os.environ["OPENAI_BASE_URL"] = URLS["openai"]
    os.environ.pop("OPENAI_API_BASE", None)
    os.environ.pop("OPENROUTER_API_KEY", None)
    os.environ.pop("OPENAI_SEED", None)
    os.environ["MEM0_TELEMETRY"] = "false"
    os.environ["GRAPHITI_TELEMETRY_ENABLED"] = "false"


def db_port(service, port, project=None):
    cmd = ["docker", "compose", "-f", HERE / "compose.yaml"]
    if project:
        cmd.extend(("-p", project))
    cmd.extend(("port", service, str(port)))
    address = subprocess.check_output(cmd, text=True).strip()
    host, port = address.split(":")
    if host != "127.0.0.1":
        raise ValueError(f"Expected a dedicated loopback binding for {service}.")
    return int(port)


def load_cases(path, case):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DATA_SHA:
        raise ValueError("Dataset hash differs from the 100-case ContextHub reference.")
    cases = {ep["episode_id"]: ep for ep in json.loads(data)}
    if case and case not in cases:
        raise ValueError(f"Unknown case {case}")
    return {case: cases[case]} if case else cases


def main():
    from providers import MEMORY_MODELS, ROUTES

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("system", choices=SYSTEMS)
    scope = p.add_mutually_exclusive_group(required=True)
    scope.add_argument("--case", help="One episode ID, e.g. pl_001")
    scope.add_argument(
        "--all", action="store_true", help="Run all 100 episodes for this system"
    )
    p.add_argument(
        "--exclude-case",
        action="append",
        default=[],
        metavar="ID",
        help="Omit a completed episode from --all (repeatable)",
    )
    p.add_argument("--memory-provider", choices=MEMORY_MODELS, default="deepseek")
    p.add_argument(
        "--isolated-case",
        action="store_true",
        help="Keep a single case's manifest and summary in its own directory",
    )
    p.add_argument(
        "--graphiti-project",
        help="Dedicated Docker Compose project for this Graphiti worker",
    )
    p.add_argument("--data", required=True, type=Path)
    p.add_argument(
        "--output", required=True, type=Path, help="Output root, grouped by system"
    )
    p.add_argument("--meme", type=Path, default=ROOT / "outputs/meme32k-upstream")
    p.add_argument(
        "--providers",
        type=Path,
        help="Optional private ContextHub provider configuration",
    )
    args = p.parse_args()
    if args.exclude_case and not args.all:
        p.error("--exclude-case requires --all")
    if args.isolated_case and not args.case:
        p.error("--isolated-case requires --case")
    if args.graphiti_project and args.system != "graphiti":
        p.error("--graphiti-project requires the graphiti baseline")
    internal = MEMORY_MODELS[args.memory_provider]
    repo = args.meme.resolve()
    check_source(repo, MEME, "meme.patch")
    if args.system == "llm-wiki":
        check_source(repo / "code/.deps/claude-memory-compiler", WIKI, "wiki.patch")
    cases = load_cases(args.data, args.case)
    for excluded in args.exclude_case:
        if excluded not in cases:
            p.error(f"Invalid or repeated excluded case: {excluded}")
        del cases[excluded]
    if not cases:
        p.error("The selected case list is empty")
    out = args.output.resolve() / args.system
    out.mkdir(parents=True, exist_ok=True)
    checkpoint_dir = out / args.case if args.isolated_case else out
    checkpoint_dir.mkdir(exist_ok=True)
    # Official Graphiti reset clears a whole Neo4j instance. One worker per instance,
    # including runs targeting different output directories in this checkout.
    port = None
    if args.system == "graphiti":
        port = db_port("neo4j", 7687, args.graphiti_project)
        name = (
            f".graphiti-run-{port}.lock"
            if args.graphiti_project
            else ".graphiti-run.lock"
        )
        lock_path = repo / name
    else:
        lock_path = checkpoint_dir / ".run.lock"
    lock = lock_path.open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    configure_keys(args.system, args.providers, args.memory_provider)
    sys.path.insert(0, str(repo / "code"))
    from eval.run_agent import create_agent, run_episode
    from eval.judge import LLMJudge, judge_episode
    from eval.budget_tracker import get_tracker
    from openai import OpenAI
    from report_usage import report_case
    import baseline_usage

    baseline_usage.install()

    packages = ["openai"]
    if args.system == "mem0":
        packages += ["mem0ai", "qdrant-client", "tiktoken"]
    if args.system == "graphiti":
        packages += ["graphiti-core", "neo4j"]
    protocol = dict(
        system=args.system,
        meme=MEME,
        wiki=WIKI if args.system == "llm-wiki" else None,
        data_sha256=DATA_SHA,
        cases=list(cases),
        memory_provider=args.memory_provider,
        memory_base_url=ROUTES[internal][0],
        memory=internal,
        reasoning_effort="low",
        answer=internal if args.system == "llm-wiki" else ANSWER,
        judge=JUDGE,
        embedding="text-embedding-3-small" if len(packages) > 1 else None,
        packages={k: metadata.version(k) for k in packages},
        scripts={
            n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
            for n in (
                "run.py",
                "providers.py",
                "meme.patch",
                "accounting.patch",
                "baseline_usage.py",
                "storage.py",
                "report_usage.py",
                "wiki.patch",
                "compose.yaml",
            )
        },
    )
    manifest = checkpoint_dir / "manifest.json"
    if manifest.exists():
        if json.loads(manifest.read_text())["protocol"] != protocol:
            raise ValueError("Run configuration changed. Use a new output directory.")
    else:
        write_json(manifest, {"started": now(), "protocol": protocol})
    client = OpenAI(base_url=URLS["openlux"], api_key=os.environ["OPENLUX_API_KEY"])
    tasks = Counter()
    passed = Counter()
    for case, episode in cases.items():
        folder = out / case
        folder.mkdir(exist_ok=True)
        answers, verdicts = folder / "agent.json", folder / "judge.json"
        if not answers.exists():
            agent_run = baseline_usage.start_run(folder, args.system, case, "agent")
            started = monotonic()
            os.environ["MEM0_DIR"] = str(folder / "mem0")
            os.environ["TOOL_CALL_LOG_PATH"] = str(folder / "wiki-tools.jsonl")
            print(f"{now()} {args.system} {case} start", flush=True)
            if args.system == "mem0":
                os.environ.update(
                    QDRANT_HOST="127.0.0.1", QDRANT_PORT=str(db_port("qdrant", 6333))
                )
            agent_kwargs = {}
            if args.system == "graphiti":
                agent_kwargs["neo4j_uri"] = f"bolt://127.0.0.1:{port}"
            # run_episode supplies the real answer client. The factory also constructs
            # an unused default client for MD-flat, which requires a nonempty SDK key.
            agent = create_agent(
                SYSTEMS[args.system],
                ANSWER,
                api_key="unused-explicit-answer-client",
                internal_model=internal,
                **agent_kwargs,
            )
            tracker = get_tracker()
            tracker.reset()
            # Same ID conversion as MEME's dataset_tools/unpack_dataset.py.
            result = run_episode(
                agent, {**episode, "episode_id": int(case[3:])}, client, ANSWER
            )
            result["config"] = {
                "agent_type": SYSTEMS[args.system],
                "agent_model": protocol["answer"],
                "internal_model": internal,
            }
            result["usage_run_id"] = agent_run
            result["budget"] = tracker.snapshot()
            result["elapsed_seconds"] = monotonic() - started
            for phase in ("before", "after"):
                rows = result[f"{phase}_answers"]
                if len(rows) != len(episode[f"{phase}_questions"]["questions"]) or any(
                    not r["agent_answer"].strip() for r in rows
                ):
                    raise RuntimeError(f"Incomplete {phase} answers for {case}")
            write_json(answers, result)
            if hasattr(agent, "close"):
                agent.close()
        if not verdicts.exists():
            judge_run = baseline_usage.start_run(folder, args.system, case, "judge")
            judge = LLMJudge(client, model=JUDGE)
            verdict = judge_episode(
                json.loads(answers.read_text()), judge, max_workers=2
            )
            verdict["usage_run_id"] = judge_run
            verdict["judge_config"] = {
                "judge_model": JUDGE,
                "model_calls": judge.total_calls,
            }
            write_json(verdicts, verdict)
        if not (folder / "usage-summary.json").exists():
            report_case(folder)
        judged = json.loads(verdicts.read_text())
        for q in judged["after_answers"]:
            task = q["task_type"].split(" (")[0]
            tasks[task] += 1
            passed[task] += (
                q["pass_type"] == "real"
                if task in ("Cas", "Abs", "Del")
                else q["u_pass"]
            )
    total = sum(tasks.values())
    last_judgment = max((out / case / "judge.json").stat().st_mtime for case in cases)
    finished = datetime.fromtimestamp(last_judgment, ZoneInfo("Asia/Hong_Kong"))
    summary = {
        "started": json.loads(manifest.read_text())["started"],
        "finished": finished.isoformat(timespec="seconds"),
        "system": args.system,
        "cases": len(cases),
        "full_100": len(cases) == 100,
        "passed": sum(passed.values()),
        "total": total,
        "item_accuracy": sum(passed.values()) / total,
        "task_mean": sum(passed[t] / tasks[t] for t in tasks) / len(tasks),
        "tasks": {t: {"passed": passed[t], "total": n} for t, n in tasks.items()},
    }
    write_json(checkpoint_dir / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
