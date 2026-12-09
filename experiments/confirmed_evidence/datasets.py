"""Normalize public benchmark inputs and keep each question at its original cutoff."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from collections.abc import Callable
import json

from memory_bench.models import BenchmarkSample, MemoryEvent, Session
from memory_bench.benchmarks.derivemem.adapter import DeriveMemAdapter, DeriveMemConfig
from memory_bench.benchmarks.derivemem.prompts import memory_prompt


@dataclass
class Phase:
    name: str
    sample: BenchmarkSample
    messages: list
    timestamps: list
    queries: list
    events: dict
    reader_prompt: Callable[[dict, str], str]


def attach_sources(messages, sessions, ledger):
    for batch, session in zip(messages, sessions, strict=True):
        for message, event in zip(batch, session.events, strict=True):
            raw = ledger[event.id]
            message["source_event"] = dict(
                id=event.id, session_id=session.id, time=raw["time"],
                speaker=event.speaker_id or event.role, source=raw["source"], text=raw["text"],
            )
    return messages


def meme_phases(episode):
    def iso(value):
        return datetime.strptime(value, "%Y/%m/%d (%a) %H:%M").isoformat(timespec="minutes")

    template = Path(__file__).with_name("meme-answer.txt").read_text()

    def prompt(q, evidence):
        return template.format(context=evidence, question=q["question"])

    case = episode["episode_id"]
    sessions, messages, timestamps, ledger = [], [], [], {}
    for i, session in enumerate(episode["sessions"], 1):
        sid = f"s{i:02}"
        timestamp = session["timestamp"]
        time = iso(timestamp)
        events, writer_messages = [], []
        for j, message in enumerate(session["conversation"]):
            key = f"{sid}m{j:02}"
            role, content = message["role"], message["content"]
            ledger[key] = dict(event_id=key, time=time, source=role, text=content)
            events.append(
                MemoryEvent(
                    id=key,
                    role=role,
                    content=content,
                    timestamp=time,
                    session_id=sid,
                    speaker_id=role,
                    metadata={"source": role, "raw_text": content},
                )
            )
            writer_messages.append(dict(role=role, content=content))
        sessions.append(Session(id=sid, events=tuple(events), timestamp=time))
        messages.append(writer_messages)
        timestamps.append(timestamp)
    attach_sources(messages, sessions, ledger)
    for phase in ("before", "after"):
        block = episode[phase + "_questions"]
        stop = block["position_after_session"] + 1
        if not 1 <= stop <= len(sessions):
            raise ValueError("MEME cutoff outside the episode")
        sample = BenchmarkSample(case, 0, tuple(sessions[:stop]), ())
        queries = [
            dict(query_id=f"q{i:03}", question=q["question"], as_of=sessions[stop - 1].timestamp)
            for i, q in enumerate(block["questions"])
        ]
        events = {e.id: ledger[e.id] for session in sample.sessions for e in session.events}
        yield Phase(phase, sample, messages[:stop], timestamps[:stop], queries, events, prompt)


def memderive_phase(world_dir):
    def rows(name):
        return [json.loads(line) for line in (world_dir / name).read_text().splitlines()]

    world = world_dir.name
    chronicle = rows("chronicle.jsonl")
    adapter = DeriveMemAdapter(DeriveMemConfig(data_root=world_dir.parent, world_ids=(world,)))
    sample = adapter.normalize(
        dict(world_id=world, chronicle=chronicle, queries=[], gold=[]), 0, None
    )
    messages = [
        [dict(role=e.role, content=e.content, timestamp=e.timestamp) for e in s.events]
        for s in sample.sessions
    ]
    ledger = {e["event_id"]: e for e in chronicle}
    attach_sources(messages, sample.sessions, ledger)
    return Phase(
        world,
        sample,
        messages,
        [s.events[0].timestamp for s in sample.sessions],
        rows("queries.jsonl"),
        ledger,
        lambda q, evidence: memory_prompt(q, [evidence], world),
    )
