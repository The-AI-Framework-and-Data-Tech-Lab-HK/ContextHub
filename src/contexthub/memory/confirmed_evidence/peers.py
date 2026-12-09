from ..contracts import ref_of
from ..retriever import SearchHit


async def add_peers(payload, labels, returned, eligible, groups, builder, ctx, purpose):
    refmap = {ref_of(h.memory): label for label, h in labels.items()}
    allowed = eligible.keys() | returned
    matched = {}
    for g in groups:
        refs = set(g["members"])
        if g["type"] == "complement" and refs & returned and len(refs & allowed) >= 2:
            matched[g["group_id"]] = refs & allowed
    additions = set().union(*matched.values()) - refmap.keys()
    extra = [SearchHit(eligible[r], 0.0, ("lookup_group",)) for r in sorted(additions)]
    if purpose in ("answer", "policy"):
        extra = await builder.rule_states(extra, ctx)
    state = payload["state"]
    for h in extra:
        lab = f"M{len(labels) + 1}"
        labels[lab] = h
        refmap[ref_of(h.memory)] = lab
        state["memories"][lab] = {
            k: h.memory[k]
            for k in (
                "text",
                "type",
                "status",
                "temporal_scope",
                "affected_fact_states",
            )
            if k in h.memory
        }
        payload["questions"][lab] = builder.selector.usefulness(lab)
    original_groups = state.get("groups", [])
    membership = {
        frozenset(g["members"]) for g in original_groups if g["type"] == "complement"
    }
    for refs in matched.values():
        members = sorted((refmap[r] for r in refs), key=lambda lab: int(lab[1:]))
        if frozenset(members) not in membership:
            state.setdefault("groups", []).append(
                dict(type="complement", members=members)
            )
            membership.add(frozenset(members))
