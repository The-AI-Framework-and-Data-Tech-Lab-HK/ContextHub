"""Run the shared selector from a saved MEME phase or MemDerive world of retrieval inputs."""

import argparse
import asyncio
from collections import Counter
from pathlib import Path
import os

import httpx

from contexthub.memory.confirmed_evidence.selector import InsufficientPositions, select_question
from contexthub.memory.confirmed_evidence import policy
from .transport import read, save, cached
from contexthub.llm.jev_client import JevClient, JEV_ENDPOINT


async def run_panel(source, dest, *, live=False, memory_cache=None, verify=False):
    if dest.resolve() in {source.resolve(), memory_cache.resolve() if memory_cache else None}:
        raise ValueError("Use a separate destination for generated packets")
    atoms = read(source / "atoms.json")
    headers = {"Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"]} if live else None
    limit = asyncio.Semaphore(4)
    async with httpx.AsyncClient(timeout=150) as client:

        async def one(input_file):
            name = input_file.name
            combined = read(input_file)
            cap = read(source / "caps" / name)
            query_id = input_file.stem
            last_stage = None

            async def ask(stage, body):
                nonlocal last_stage
                last_stage = stage
                folder = "rank-jev" if stage.endswith("rank") else "review-jev"
                archive = source if stage.startswith("strict") else memory_cache
                local = dest / stage / name
                key = policy.digest(body)
                receipts = [local]
                if archive is not None:
                    receipts.append(archive / folder / name)
                for path in receipts:
                    if path.is_file():
                        response = read(path)
                        if response["key"] == key:
                            if response.get("error") == "jev_input_overflow":
                                raise OverflowError("Jev full-state token limit")
                            assert response["response"]["model"] == "jev-1.13.0"
                            return JevClient._answers(response["response"], body["questions"])
                if not live:
                    raise FileNotFoundError(
                        f"No matching replay receipt for {source.name}/{stage}/{name} ({key})"
                    )
                target = local if not local.exists() else local.parent / key / name
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    response = await cached(
                        client, JEV_ENDPOINT, headers, body, target, "jev-1.13.0"
                    )
                except OverflowError as exc:
                    if str(exc) == "Jev full-state token limit":
                        save(local, {"key": key, "error": "jev_input_overflow"})
                    raise
                if target != local:
                    save(local, response)
                return JevClient._answers(response["response"], body["questions"])

            async with limit:
                try:
                    picked = await select_question(
                        combined, atoms, cap, ask
                    )
                except InsufficientPositions as exc:
                    if verify:
                        raise
                    return dict(
                        id=query_id,
                        status="insufficient_positions",
                        stage=last_stage,
                        detail=str(exc),
                    )
                except OverflowError as exc:
                    if str(exc) != "Jev full-state token limit" or verify:
                        raise
                    return dict(id=query_id, status="jev_input_overflow", stage=last_stage)

                archive = source if picked["route"] == "strict" else memory_cache
                for key, folder in (
                    ("candidates", "rank-inputs"),
                    ("initial", "initial"),
                    ("review", "review-inputs"),
                    ("packet", "confirmed"),
                ):
                    if verify:
                        assert archive is not None and picked[key] == read(
                            archive / folder / name
                        ), (source, name, key)
                    save(dest / folder / name, picked[key])
                return dict(
                    id=query_id,
                    route=picked["route"],
                    status="confirmed",
                    key=picked["packet"]["key"],
                )

        inputs = sorted((source / "rank-inputs").glob("*.json"))
        assert inputs
        records = await asyncio.gather(*(one(path) for path in inputs))
    save(dest / "ranking-manifest.json", records)
    print(
        source.parent.name,
        source.name,
        dict(Counter(r.get("route", r["status"]) for r in records)),
        flush=True,
    )
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--memory-cache", type=Path)
    args = parser.parse_args()
    asyncio.run(
        run_panel(
            args.source,
            args.destination,
            live=args.live,
            verify=args.verify,
            memory_cache=args.memory_cache,
        )
    )
