"""Read the scoped source ledger and rank visible sessions with BM25."""

from collections import Counter
from datetime import datetime, timezone
from functools import cache
from math import log
import re

from ..contracts import ref_of
from ..groups import scope_prefix
from ..retriever import allowed_cte
from ..storage import SCOPE


def instant(value):
    dt = datetime.fromisoformat(value)
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(
        timezone.utc
    )


def top_sessions(sessions, question, as_of):
    cutoff = instant(as_of) if as_of else None
    documents = []
    for events in sessions:
        if not events or (
            cutoff
            and any(e["timestamp"] and instant(e["timestamp"]) > cutoff for e in events)
        ):
            continue
        lines = [f"[session_id: {events[0]['session_id']}]"]
        for e in events:
            lines.append(
                f"[event_id: {e['id']}][time: {e['timestamp'] or 'unknown'}]"
                f"[role: {e['role']}][speaker: {e['speaker']}] {e['content']}"
            )
        terms = re.findall(r"[a-z0-9]+", "\n".join(lines).lower())
        documents.append((events, Counter(terms), len(terms)))
    if not documents:
        return []
    count = len(documents)
    df = Counter(t for _, freq, _ in documents for t in freq)
    avg = max(sum(n for _, _, n in documents) / count, 1)
    query = re.findall(r"[a-z0-9]+", question.lower())

    def score(doc):
        _, freq, n = doc
        return sum(
            log(1 + (count - df[t] + 0.5) / (df[t] + 0.5))
            * freq[t]
            * 2.5
            / (freq[t] + 1.5 * (0.25 + 0.75 * n / avg))
            for t in query
            if t in freq
        )

    return [events for events, _, _ in sorted(documents, key=score, reverse=True)[:15]]


async def load_sources(context, purpose):
    scope, cutoff = context.trace, context.session_seq
    async with context.store.pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT session_seq,timestamp,messages FROM session_records WHERE {SCOPE} "
            "AND session_seq <= $4 ORDER BY session_seq",
            *scope.args,
            cutoff,
        )
        memories = await conn.fetch(
            """SELECT m.memory_id,m.version,m.type,m.text,m.origin,m.status,m.invalidated,
                      m.temporal_scope,m.basis_refs,s.message_refs FROM memories m LEFT JOIN memory_sources s
               USING(tenant_id,namespace,owner_id,memory_id,version)
               WHERE m.tenant_id=$1 AND m.namespace=$2 AND m.owner_id=$3
                 AND m.created_in_session <= $4""",
            *scope.args,
            cutoff,
        )
        groups = await conn.fetch(
            "SELECT * FROM groups WHERE starts_with(group_id,$1) ORDER BY group_id",
            scope_prefix(scope),
        )
        eligible = {}
        for mode in dict.fromkeys(("answer", purpose)):
            records = await conn.fetch(
                allowed_cte(mode)
                + " SELECT memory_id,version,type,text,status,temporal_scope,affected_matter_ids FROM allowed",
                *scope.args,
                cutoff,
            )
            eligible[mode] = {ref_of(r): dict(r) for r in records}

    sessions, events, by_position = [], {}, {}
    for row in rows:
        batch = []
        seq = row["session_seq"]
        for msg in row["messages"]:
            n = msg["message_no"]
            event = msg.get("source_event") or {
                "id": f"s{seq:02}m{n - 1:02}",
                "session_id": f"s{seq:02}",
                "time": msg.get("timestamp") or row["timestamp"],
                "source": msg["role"],
                "speaker": msg["role"],
                "text": msg["content"],
            }
            event = dict(
                event,
                timestamp=msg.get("timestamp") or event["time"],
                role=msg["role"],
                content=msg["content"],
                position=(seq, n),
            )
            if event["id"] in events:
                raise ValueError("Duplicate source event ID in this memory scope")
            events[event["id"]] = event
            by_position[seq, n] = event
            batch.append(event)
        sessions.append(batch)
    records = {ref_of(row): row for row in memories}

    @cache
    def origins(ref):
        r = records[ref]
        if r["invalidated"] or r["status"] == "deleted":
            return set()
        if r["origin"] == "derived":
            return set().union(*(origins(key) for key in r["basis_refs"]))
        return {(m["session_seq"], m["message_no"]) for m in r["message_refs"] or []}

    forgotten = {
        (m["session_seq"], m["message_no"])
        for row in memories
        if row["status"] == "deleted"
        for m in row["message_refs"] or []
    }
    sessions = [
        [e for e in batch if e["position"] not in forgotten] for batch in sessions
    ]
    atoms = {}
    for ref, r in records.items():
        sources = [by_position[k] for k in sorted(origins(ref))]
        atoms[ref] = dict(
            text=r["text"],
            ids=[s["id"] for s in sources],
            time=sources[-1]["timestamp"] if sources else None,
            provenance=f"contexthub {r['type']}/{r['origin']}/{r['status']}/{r['temporal_scope']}",
        )
    for key, e in events.items():
        atoms["raw:" + key] = dict(
            text=e["text"], ids=[key], time=e["time"], provenance=e["source"]
        )
    return sessions, events, records, atoms, eligible, groups
