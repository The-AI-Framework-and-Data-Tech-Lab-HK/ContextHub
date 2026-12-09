"""Versioned relationships used for candidate discovery, never for changing memory status."""

import json
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from .contracts import Contract, ref_of
from .model_io import LocalReferences, validated_completion
from .retriever import HISTORY_ELIGIBILITY, SearchHit, allowed_cte, fuse, lexical_query
from .storage import SCOPE


class NewGroup(Contract):
    type: Literal["duplicate", "complement", "contradiction", "temporal_related"]
    members: list[str]


class GroupDecision(Contract):
    create: list[NewGroup]
    join: list[str]


def scope_prefix(scope):
    # Memory IDs are scoped in the memories primary key. Keep that isolation in
    # the group ID itself so even coincident memory IDs cannot link two owners.
    return str(uuid5(NAMESPACE_URL, scope.model_dump_json())) + "/"


async def visible_groups(conn, context, purpose, cutoff, seeds):
    if not seeds:
        return {}
    rows = await conn.fetch(
        allowed_cte(purpose)
        + """
        SELECT g.group_id, g.type AS relation_type, m.*
        FROM groups g
        JOIN memories anchor ON anchor.memory_id::text || ':' || anchor.version::text = g.members[1]
        JOIN allowed m ON (m.memory_id::text || ':' || m.version::text) = ANY(g.members)
        WHERE g.members && $5::text[] AND starts_with(g.group_id,$6)
          AND anchor.tenant_id=$1 AND anchor.namespace=$2 AND anchor.owner_id=$3
          AND anchor.created_in_session <= $4
        ORDER BY g.group_id,m.memory_id,m.version""",
        *context.trace.args,
        cutoff,
        list(seeds),
        scope_prefix(context.trace),
    )
    groups = {}
    for row in rows:
        group = groups.setdefault(
            row["group_id"], {"type": row["relation_type"], "rows": {}}
        )
        group["rows"][ref_of(row)] = row
    return {gid: g for gid, g in groups.items() if len(g["rows"]) >= 2}


class MemoryGroups:
    def __init__(self, store, chat, *, retry, price, config):
        self.store, self.chat = store, chat
        self.retry, self.price, self.config = retry, price, config

    async def maintain(self, context):
        async with self.store.pool.acquire() as conn:
            rows = await conn.fetch(
                allowed_cte("history")
                + " SELECT * FROM allowed WHERE created_in_session=$4 ORDER BY memory_id,version",
                *context.trace.args,
                context.session_seq,
            )
        # Include versions written by propagation and repair. Visit each unordered pair once.
        for focus in rows:
            await self.assign(focus, context)

    async def candidates(self, conn, focus, context):
        # Use exact topic matches to fill the entity/matter shortlist, then
        # seek applicable rules (or concrete facts for a newly arrived rule).
        parts = focus["rule_parts"] or {}
        lookup = parts.get("condition") or focus["text"]
        tsquery = lexical_query("$11", "$12")
        rows = await conn.fetch(
            f"""WITH earlier AS NOT MATERIALIZED (
                SELECT *, memory_embedding <=> $8::vector AS distance,
                       CASE WHEN type='rule' AND rule_parts->>'condition' IS NOT NULL
                            THEN to_tsvector($11::regconfig,rule_parts->>'condition')
                            ELSE search_vector END AS condition_terms
                FROM memories WHERE {SCOPE} AND {HISTORY_ELIGIBILITY}
                  AND (created_in_session,memory_id,version) < ($4,$5::uuid,$6::integer)
            ), subject_matches AS (
                SELECT * FROM earlier WHERE memory_id=$5 OR entities && $7::text[] OR topics && $13::text[]
                ORDER BY (memory_id=$5) DESC,(entities && $7::text[]) DESC,
                         distance NULLS LAST,memory_id,version DESC LIMIT $9
            ), applicable AS (
                SELECT * FROM earlier WHERE type<>$10 AND
                    (memory_embedding IS NOT NULL OR condition_terms @@ {tsquery})
                ORDER BY ts_rank_cd(condition_terms,{tsquery}) DESC NULLS LAST,
                         distance NULLS LAST,memory_id,version DESC LIMIT $9
            )
            SELECT * FROM subject_matches UNION ALL SELECT * FROM applicable""",
            *context.trace.args,
            context.session_seq,
            focus["memory_id"],
            focus["version"],
            focus["entities"],
            focus["memory_embedding"],
            self.config.hybrid_limit,
            focus["type"],
            self.store.config.text_config,
            lookup,
            focus["topics"],
        )
        return {ref_of(row): row for row in rows}

    async def assign(self, focus, context):
        key = ref_of(focus)
        async with self.store.pool.acquire() as conn:
            candidates = await self.candidates(conn, focus, context)
            if not candidates:
                return
            existing = await visible_groups(
                conn, context, "history", context.session_seq, candidates
            )
        for group in existing.values():
            candidates.update(group["rows"])
        candidates.pop(key, None)
        refs = LocalReferences(candidates.values())
        group_ids = {f"G{i}": gid for i, gid in enumerate(sorted(existing), 1)}

        def description(row):
            return {
                field: row[field]
                for field in (
                    "text",
                    "type",
                    "status",
                    "temporal_scope",
                    "created_in_session",
                    "timestamp",
                )
            }

        payload = {
            "focus": description(focus),
            "candidates": {
                refs.encode(k): description(r) for k, r in candidates.items()
            },
            "groups": {
                label: {
                    "type": existing[gid]["type"],
                    "members": [
                        refs.encode(k) for k in existing[gid]["rows"] if k != key
                    ],
                }
                for label, gid in group_ids.items()
            },
        }

        def validate(raw):
            decision = GroupDecision.model_validate_json(raw)
            if not set(decision.join) <= group_ids.keys():
                raise ValueError("join must use supplied group identifiers")
            for proposal in decision.create:
                if not proposal.members or len(set(proposal.members)) != len(
                    proposal.members
                ):
                    raise ValueError("a new group needs distinct candidate members")
                for label in proposal.members:
                    refs.decode(label)
            return decision

        decision = await validated_completion(
            self.chat,
            context,
            stage="memory_groups",
            log_stage="groups.assignment",
            rendered=self.store.prompts.text("memory_groups")
            + "\n"
            + json.dumps(payload, ensure_ascii=False),
            retry=self.retry,
            price=self.price,
            validate=validate,
        )
        if not decision.create and not decision.join:
            return
        prefix = scope_prefix(context.trace)
        created = []
        joined = sorted({group_ids[label] for label in decision.join})
        async with self.store.pool.acquire() as conn, conn.transaction():
            for gid in joined:
                await conn.execute(
                    "UPDATE groups SET members=array_append(members,$2) WHERE group_id=$1 AND NOT ($2=ANY(members))",
                    gid,
                    key,
                )
            for proposal in decision.create:
                others = sorted(refs.decode(m) for m in proposal.members)
                members = [
                    key,
                    *others,
                ]  # The first member dates the creation of the group.
                gid = prefix + str(
                    uuid5(NAMESPACE_URL, json.dumps([proposal.type, sorted(members)]))
                )
                await conn.execute(
                    "INSERT INTO groups(group_id,type,members) VALUES($1,$2,$3) ON CONFLICT DO NOTHING",
                    gid,
                    proposal.type,
                    members,
                )
                created.append(
                    {"group_id": gid, "type": proposal.type, "members": members}
                )
        await self.store.record(
            context,
            "groups.assigned",
            {"focus": key, "created": created, "joined": joined},
        )

    async def expand(
        self, hits, context, purpose, cutoff, query, vector, *, for_selector
    ):
        seeds = [ref_of(h.memory) for h in hits]
        async with self.store.pool.acquire() as conn:
            groups = await visible_groups(conn, context, purpose, cutoff, seeds)
            if not groups:
                return hits if for_selector else hits[:15]
            memberships = {}
            for gid, group in groups.items():
                for key in group["rows"]:
                    memberships.setdefault(key, []).append(gid)
            keys = sorted(set(seeds) | memberships.keys())
            # Rank the entire expanded pool with the original question. Group
            # membership grants admission, not an automatic slot in the answer.
            tsquery = lexical_query("$6", "$7")
            ranked = await conn.fetch(
                allowed_cte(purpose)
                + f"""
                SELECT *, ts_rank_cd(search_vector,{tsquery}) AS lexical,
                       memory_embedding <=> $8::vector AS distance
                FROM allowed
                WHERE (memory_id::text || ':' || version::text)=ANY($5::text[])
                ORDER BY memory_id,version""",
                *context.trace.args,
                cutoff,
                keys,
                self.store.config.text_config,
                query,
                vector,
            )
        text_rows = sorted(
            (r for r in ranked if r["lexical"]), key=lambda r: -r["lexical"]
        )
        vector_rows = sorted(
            (r for r in ranked if r["distance"] is not None),
            key=lambda r: r["distance"],
        )
        ordered = fuse(
            text_rows, vector_rows, [], purpose, self.config, candidate_union=True
        )
        seen = {ref_of(h.memory) for h in ordered}
        ordered.extend(
            SearchHit(dict(r), 0, ()) for r in ranked if ref_of(r) not in seen
        )
        await self.store.record(
            context,
            "groups.expansion",
            {
                "seeds": seeds,
                "candidates": keys,
                "groups": {
                    gid: {"type": g["type"], "members": list(g["rows"])}
                    for gid, g in groups.items()
                },
            },
        )
        # Only the selector receives this metadata. The final answer uses original memories.
        for hit in ordered:
            hit.memory["group_types"] = {
                gid: groups[gid]["type"]
                for gid in memberships.get(ref_of(hit.memory), ())
            }
        return ordered if for_selector else ordered[:15]
