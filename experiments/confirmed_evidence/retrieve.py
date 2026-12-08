"""Build selector inputs from one question-visible, isolated memory store."""

import asyncio
from contextvars import ContextVar
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import httpx

from contexthub.memory.calls import CallContext
from contexthub.memory.retriever import SearchHit, allowed_cte, answer_purpose
from contexthub.memory.contracts import ref_of
from memory_bench.backends.retrieval import PersistentRetrievalBackend, PersistentRetrievalConfig
from memory_bench.models import RetrievalQuery
from . import dated_lookup as baseline
from .compact_jev import encode
from .owner_lookup import install as install_owner, EXPLICIT
from .policy import tokens, digest, answer_body, ranked, make_context, nonoverlap_pack
from .transport import save, read, cached
from contexthub.llm.jev_client import JevClient, JEV_ENDPOINT
from .selector import RAW_FORMAT


async def export_atoms(engine, sessions):
    async with engine.store.pool.acquire() as conn:
        rows = await conn.fetch("""SELECT m.memory_id::text||':'||m.version AS ref,m.text,m.type,m.origin,
            m.status,m.temporal_scope,m.invalidated,m.basis_refs,s.message_refs FROM memories m
            LEFT JOIN memory_sources s USING(tenant_id,namespace,owner_id,memory_id,version)""")
    mem = {r["ref"]: r for r in rows}
    events = {(i, j): e for i, s in enumerate(sessions, 1) for j, e in enumerate(s.events, 1)}

    @cache
    def origins(key):
        row = mem[key]
        if row["invalidated"] or row["status"] == "deleted":
            return set()
        if row["origin"] == "derived":
            return set().union(*(origins(ref) for ref in row["basis_refs"]))
        return {(m["session_seq"], m["message_no"]) for m in row["message_refs"] or []}

    atoms = {}
    for ref, row in mem.items():
        sources = [events[x] for x in sorted(origins(ref))]
        atoms[ref] = dict(
            text=row["text"],
            ids=[e.id for e in sources],
            time=sources[-1].timestamp if sources else None,
            provenance=f"contexthub {row['type']}/{row['origin']}/{row['status']}/{row['temporal_scope']}",
        )
    return atoms


def install_peers(engine, mem, groups):
    selector = engine.contexts.selector
    original_add = selector.add_lookup

    async def add(payload, labels, hits, retriever, ctx, purpose):
        checks = await original_add(payload, labels, hits, retriever, ctx, purpose)
        trace = baseline.audit.get()
        returned = set(trace.get("returned_refs", []))
        refmap = {baseline.ref_of(h.memory): label for label, h in labels.items()}
        allowed = mem[purpose].keys() | returned
        matched = {}
        for g in groups:
            refs = set(g["members"])
            if g["type"] == "complement" and refs & returned and len(refs & allowed) >= 2:
                matched[g["group_id"]] = refs & allowed
        additions = set().union(*matched.values()) - refmap.keys()
        extra = [SearchHit(mem[purpose][r], 0.0, ("lookup_group",)) for r in sorted(additions)]
        if purpose in ("answer", "policy"):
            extra = await engine.contexts.rule_states(extra, ctx)
        state = payload["state"]
        for h in extra:
            lab = f"M{len(labels) + 1}"
            labels[lab] = h
            refmap[baseline.ref_of(h.memory)] = lab
            state["memories"][lab] = {
                k: h.memory[k]
                for k in ("text", "type", "status", "temporal_scope", "affected_fact_states")
                if k in h.memory
            }
            payload["questions"][lab] = selector.usefulness(lab)
        original_groups = state.get("groups", [])
        membership = {frozenset(g["members"]) for g in original_groups if g["type"] == "complement"}
        for refs in matched.values():
            members = sorted((refmap[r] for r in refs), key=lambda lab: int(lab[1:]))
            if frozenset(members) not in membership:
                state.setdefault("groups", []).append(dict(type="complement", members=members))
                membership.add(frozenset(members))
        trace["packing_groups"] = sorted(
            sorted(baseline.ref_of(labels[l].memory) for l in group) for group in membership
        )
        trace["matched"] = {gid: sorted(refs) for gid, refs in matched.items()}
        trace["added_peers"] = sorted(additions)
        return checks

    selector.add_lookup = add


class Captured(Exception):
    pass


capture = ContextVar("captured_rows")


def instrument(engine, out):
    selector = engine.contexts.selector
    original = selector.select

    async def select(question, hits, context, **kwargs):
        capture.get()["scores"] = {ref_of(h.memory): h.score for h in hits}
        return await original(question, hits, context, **kwargs)

    selector.select = select
    record = engine.store.record

    async def stop_at_selector(context, stage, payload, **kwargs):
        if stage == "context_selection.input":
            capture.get().update(body=encode(payload["request"]), refs=payload["reference_map"])
            raise Captured
        return await record(context, stage, payload, **kwargs)

    engine.store.record = stop_at_selector
    resolver = selector.target_resolver
    resolve = resolver.resolve

    async def reuse_exact_target(question, memories, ctx):
        path = (out / "query-target") / (digest([question, memories]) + ".json")
        if path.exists():
            return read(path)
        result = await resolve(question, memories, ctx)
        save(path, result)
        return result

    resolver.resolve = reuse_exact_target


async def freeze(engine, scope, question, cutoff):
    d = {}
    t = capture.set(d)
    t2 = baseline.audit.set({})
    try:
        try:
            await engine.contexts.select(
                question, CallContext(engine.store, scope, cutoff, engine.code_version)
            )
        except Captured:
            pass
        assert "refs" in d and set(d["refs"]) == set(d["body"]["state"]["memories"])
        d["groups"] = [
            [d["refs"][l] for l in g.split()[1:]]
            for g in d["body"]["state"].get("groups", [])
            if g.startswith("C ")
        ]
        return d
    finally:
        baseline.audit.reset(t2)
        capture.reset(t)


async def retrieve(engine, scope, sample, panel, events, namespace, reader_prompt, out):
    limit = asyncio.Semaphore(4)

    async def run_all(fn):
        async def one(q):
            async with limit:
                await fn(q)

        async with asyncio.TaskGroup() as tasks:
            for q in panel:
                tasks.create_task(one(q))

    atoms = await export_atoms(engine, sample.sessions)
    raw = {
        "raw:" + key: dict(text=e["text"], ids=[key], time=e["time"], provenance=e["source"])
        for key, e in events.items()
    }
    save(out / "atoms.json", atoms | raw)
    cutoff = len(sample.sessions)
    instrument(engine, out)
    headers = {"Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"]}
    async with httpx.AsyncClient(timeout=150) as client:

        async def budgets(q):
            name = q["query_id"] + ".json"
            dest = (out / "caps") / name
            if dest.exists():
                return
            path = (out / "cap-inputs") / name
            if not path.exists():
                save(path, await freeze(engine, scope, q["question"], cutoff))
            d = read(path)
            body = d["body"]
            res = await cached(
                client, JEV_ENDPOINT, headers, body, (out / "cap-jev") / name, "jev-1.13.0"
            )
            order = ranked(
                body, d["refs"], d["scores"], JevClient._answers(res["response"], body["questions"])
            )
            refs = nonoverlap_pack(
                list(dict.fromkeys(order["reserved"] + order["ranked"])),
                set(map(frozenset, d["groups"])),
            )
            evidence = make_context(refs, atoms)
            prompt = reader_prompt(q, evidence)
            save(
                dest,
                dict(
                    refs=refs,
                    cap=tokens(evidence),
                    prompt_tokens_cap=tokens(prompt),
                    template=answer_body(prompt),
                ),
            )

        await run_all(budgets)
    async with engine.store.pool.acquire() as conn:
        mem = {}
        for purpose in sorted({"answer", *(answer_purpose(q["question"]) for q in panel)}):
            rows = await conn.fetch(
                allowed_cte(purpose) + " SELECT * FROM allowed", *scope.args, cutoff
            )
            mem[purpose] = {ref_of(r): dict(r) for r in rows}
        groups = [dict(r) for r in await conn.fetch("SELECT * FROM groups ORDER BY group_id")]
    save(
        out / "eligible-sources.json",
        {
            purpose: sorted({eid for ref in rows for eid in atoms[ref]["ids"]})
            for purpose, rows in mem.items()
        },
    )
    rules = [
        (k, m[1], m[2])
        for k, r in mem["answer"].items()
        if r["type"] == "rule" and (m := baseline.rule_pattern.search(r["text"]))
    ]
    baseline.install(engine, rules, atoms, events)
    install_owner(engine, baseline.audit, EXPLICIT)
    install_peers(engine, mem, groups)
    with TemporaryDirectory() as tmp:
        bm = PersistentRetrievalBackend("bm25", PersistentRetrievalConfig(state_root=Path(tmp)))
        await bm.create_namespace(namespace, fresh=True)
        for s in sample.sessions:
            await bm.ingest(
                s.events,
                namespace,
                metadata=dict(
                    ingest_granularity="per_session",
                    session_id=s.id,
                    ingest_unit_id=f"{sample.id}:session:{s.id}",
                ),
            )
        await bm.finalize(namespace)

        async def final_inputs(q):
            name = q["query_id"] + ".json"
            dest = (out / "rank-inputs") / name
            if dest.exists():
                return
            d = await freeze(engine, scope, q["question"], cutoff)
            hits = await bm.retrieve(
                RetrievalQuery(q["question"], q["query_id"], q["as_of"], {}), namespace, top_k=15
            )
            covered = {e for r in d["refs"].values() for e in atoms[r]["ids"]}
            eids = [e for h in hits for e in h.metadata["event_ids"]]
            assert len(hits) == min(15, len(sample.sessions)) and len(set(eids)) == len(eids)
            body = d["body"]
            body["state"]["memory_format"] += RAW_FORMAT
            for i, eid in enumerate(sorted(eids), 1):
                if eid in covered:
                    continue
                lab = f"E{i}"
                e = events[eid]
                d["refs"][lab] = "raw:" + eid
                body["state"]["memories"][lab] = f"{e['time']} | {e['source']} | {e['text']}"
                body["questions"][lab] = engine.contexts.selector.usefulness(lab)
            d["bm25_sessions"] = [h.metadata["session_id"] for h in hits]
            save(dest, d)

        await run_all(final_inputs)
