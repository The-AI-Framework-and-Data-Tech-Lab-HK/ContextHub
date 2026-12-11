"""Write, retrieve and select one MEME episode or one MemDerive world in a fresh database."""

import argparse
import asyncio
import hashlib
import os
import subprocess
from pathlib import Path
import asyncpg

from contexthub.llm.request_parameters import RequestParameters
from contexthub.memory.factory import MemoryConfig, create_memory_engine
from contexthub.memory.schemas import MemoryScope

from .datasets import meme_phases, memderive_phase
from contexthub.memory.confirmed_evidence.policy import digest
from .transport import read, save
from .meme_score import request_body
from .release import check_deriveval, check_world_file, MEME_DATA_SHA256


class DeepSeekFlashParameters(RequestParameters):
    def wire(self, limit):
        return {**super().wire(limit), "thinking": {"type": "disabled"}}


async def engine_for(dsn, writer, archive):
    cfg = read(Path(__file__).with_name("memory-config.json"))
    cfg["request_parameters"]["response_archive_directory"] = str(
        archive / "http-responses"
    )
    cfg["embedding"]["response_archive_directory"] = str(
        archive / "embedding-responses"
    )
    chat_key = "OPENAI_API_KEY"
    if writer == "deepseek":
        cfg.update(
            chat_model="deepseek-flash", chat_base_url="https://api.deepseek.com"
        )
        cfg["request_parameters"] = DeepSeekFlashParameters.model_validate(
            dict(
                cfg["request_parameters"],
                reasoning_effort=None,
                output_limit_field="max_tokens",
            )
        )
        chat_key = "DEEPSEEK_API_KEY"
    elif writer == "luna":
        cfg["chat_model"] = "gpt-6-luna"
    return await create_memory_engine(
        dsn,
        MemoryConfig.model_validate(cfg),
        chat_key=os.environ[chat_key],
        embedding_key=os.environ["DASHSCOPE_API_KEY"],
        jev_key=os.environ["TYPESAFE_API_KEY"],
    )


async def run(args):
    check_deriveval()
    dsn = os.environ["CONFIRMED_EVIDENCE_DSN"]
    if args.benchmark == "meme":
        if hashlib.sha256(args.data.read_bytes()).hexdigest() != MEME_DATA_SHA256:
            raise ValueError("MEME dataset differs from the pinned 32k release")
        (episode,) = [e for e in read(args.data) if e["episode_id"] == args.case]
        phases = meme_phases(episode)
        scope = MemoryScope(
            tenant_id="meme32k", namespace=args.case, owner_id="local_base"
        )
    else:
        world = args.data.name
        for name in ("chronicle.jsonl", "queries.jsonl"):
            check_world_file(args.data, name)
        phases = [memderive_phase(args.data)]
        scope = MemoryScope(
            tenant_id="memderive",
            namespace=world + "-confirmed-20261204",
            owner_id=world,
        )
    # Avoid mixing benchmark runs in a partially populated database.
    connection = await asyncpg.connect(dsn)
    try:
        if not await connection.fetchval(
            "SELECT pg_try_advisory_lock(hashtext('confirmed-evidence-run'))"
        ):
            raise ValueError("Another experiment is using this database")
        if await connection.fetchval(
            "SELECT to_regnamespace('contexthub_memory') IS NOT NULL"
        ):
            raise ValueError("Use a fresh database for each independent case/world")
        await run_phases(args, dsn, scope, phases)
    finally:
        await connection.close()


async def run_phases(args, dsn, scope, phases):
    args.output.mkdir(parents=True, exist_ok=False)
    save(
        args.output / "run.json",
        dict(
            benchmark=args.benchmark,
            writer=args.writer,
            case=scope.namespace,
            pipeline="confirmed-evidence-2026-12-07",
            reader="gpt-6-luna",
            reasoning_effort="none",
            git_revision=subprocess.check_output(
                ["git", "-C", str(Path(__file__).parent), "rev-parse", "HEAD"],
                text=True,
            ).strip(),
        ),
    )
    writer = await engine_for(dsn, args.writer, args.output / "writer")
    try:
        latest = 0
        for phase in phases:
            dest = args.output / phase.name
            stop = len(phase.messages)
            if stop < latest:
                raise ValueError("Later phase has an earlier cutoff")
            for index in range(latest, stop):
                await writer.ingest(
                    scope,
                    index + 1,
                    phase.messages[index],
                    timestamp=phase.timestamps[index],
                    timeout_seconds=1800,
                )
            latest = stop
            await writer.store.require_complete(scope, stop)
            reader = await engine_for(dsn, "luna", dest / "retrieval")
            try:
                manifest = []
                for q in phase.queries:
                    result = await reader.context(
                        scope,
                        q["question"],
                        as_of=q["as_of"],
                        reader_prompt=lambda evidence: phase.reader_prompt(q, evidence),
                    )
                    entry = dict(
                        id=q["query_id"], status=result.status, route=result.route
                    )
                    if result.status == "confirmed":
                        prompt = phase.reader_prompt(q, result.context)
                        request = request_body(
                            [dict(role="user", content=prompt)], "none"
                        )
                        entry["key"] = digest(request)
                        save(
                            dest / "selected" / "confirmed" / (q["query_id"] + ".json"),
                            dict(
                                slots=result.slots,
                                sources=sorted(
                                    {
                                        eid
                                        for item in result.items
                                        for eid in item.source_event_ids
                                    }
                                ),
                                key=entry["key"],
                                request=request,
                            ),
                        )
                    manifest.append(entry)
                save(dest / "selected" / "ranking-manifest.json", manifest)
            finally:
                await reader.close()
    finally:
        await writer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="benchmark", required=True)
    meme = sub.add_parser("meme")
    meme.add_argument("--case", required=True)
    meme.add_argument("--writer", choices=["deepseek", "luna"], required=True)
    memderive = sub.add_parser("memderive")
    memderive.set_defaults(writer="luna")
    for command in (meme, memderive):
        command.add_argument("--data", type=Path, required=True)
        command.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
