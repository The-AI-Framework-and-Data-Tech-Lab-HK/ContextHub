"""Frozen ranking, review and packet formatting functions used by both datasets."""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
import hashlib
import json
import re

import tiktoken


@lru_cache(maxsize=1)
def encoding():
    return tiktoken.get_encoding("o200k_base")


def tokens(s):
    return len(encoding().encode_ordinary(s))


def atom_line(m):
    ids = ", ".join(m["ids"]) if m["ids"] else "none"
    return f"event_ids=[{ids}] | {m['time'] or 'unknown time'} | {m['provenance']} | {m['text']}"


def render(members, atoms):
    if len(members) == 1:
        return atom_line(atoms[members[0]])
    ids = list(dict.fromkeys(i for ref in members for i in atoms[ref]["ids"]))
    times = [atoms[ref]["time"] for ref in members if atoms[ref]["time"]]
    # Render an actual single retrieved item with its union of sources and line-level attribution.
    bundle = {
        "text": "\n" + "\n".join(atom_line(atoms[ref]) for ref in members),
        "ids": ids,
        "time": max(times, default=None),
        "provenance": "contexthub complement",
    }
    return atom_line(bundle)


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def answer_body(prompt):
    return {
        "model": "gpt-5.6-sol",
        "messages": [{"role": "user", "content": prompt}],
        "max_completion_tokens": 2048,
        "reasoning_effort": "none",
        "temperature": 0,
    }


def nonoverlap_pack(rank, groups):
    at = {ref: i for i, ref in enumerate(rank)}
    memberships = defaultdict(list)
    for members in groups:
        for ref in members:
            memberships[ref].append(members)
    chosen = []
    covered = set()
    for anchor in rank:
        if anchor in covered:
            continue
        options = []
        for members in memberships[anchor]:
            if covered.isdisjoint(members):
                peers = sorted(members - {anchor}, key=at.__getitem__)
                options.append((at[peers[0]], len(members), tuple(at[p] for p in peers), peers))
        refs = [anchor, *min(options)[-1]] if options else [anchor]
        chosen.append(refs)
        covered.update(refs)
        if len(chosen) == 15:
            break
    assert len(chosen) == 15 and set(rank[:15]) <= covered
    assert len(covered) == sum(map(len, chosen))
    return chosen


def make_context(items, atoms):
    return "\n".join(render(item, atoms) for item in items)


def pack_unseen(rank, groups):
    memberships = defaultdict(list)
    pos = {ref: i for i, ref in enumerate(rank)}
    for members in groups:
        for ref in members:
            memberships[ref].append(members)
    covered = set()
    slots = []
    for anchor in rank:
        if anchor in covered:
            continue
        candidates = {
            tuple(sorted(pos[r] for r in group - covered - {anchor}))
            for group in memberships[anchor]
        }
        candidates.discard(())
        peers = min(candidates, key=lambda p: (p[0], len(p), p)) if candidates else ()
        slot = [anchor] + [rank[i] for i in peers]
        slots.append(slot)
        covered.update(slot)
        if len(slots) == 15:
            break
    assert set(rank[:15]) <= covered and sum(map(len, slots)) == len(covered)
    return slots


MIN_VERIFICATION = 0.8


def ranked(body, refs, scores, answers):
    use = lambda l: answers[l]["noul"]
    order = sorted(refs, key=lambda l: (-use(l), -scores.get(refs[l], 0), refs[l]))
    state = body["state"]
    res = []
    if "Anchor" in answers and use("Anchor") >= MIN_VERIFICATION:
        checks = {f"V{i}": l for i, l in enumerate(state["evidence_lookup"]["matches"], 1)}
        best = max(checks, key=lambda k: (use(k), use(checks[k])))
        if use(best) >= MIN_VERIFICATION:
            res = [state["evidence_lookup"]["anchor"], checks[best]]
    return dict(ranked=[refs[l] for l in order], reserved=[refs[l] for l in res])


def collisions(slots, priority, atoms):
    owners = {}
    discard = []
    which = {ref: i for i, slot in enumerate(slots) for ref in slot}
    for ref in sorted(which, key=priority.__getitem__):
        pos = which[ref]
        ids = atoms[ref]["ids"]
        if any(e in owners and owners[e] != pos for e in ids):
            discard.append(ref)
        else:
            owners.update({e: pos for e in ids})
    return discard


def normalized(s):
    return " " + " ".join(re.findall(r"[^\W_]+", s.casefold())) + " "


def shortlist(rank, selected, hints, atoms):
    outside = [r for r in rank if r not in selected]
    names = [normalized(n) for n in hints if n and n.strip()]
    matched = [r for r in outside if any(n in normalized(atoms[r]["text"]) for n in names)]
    return list(dict.fromkeys(outside[:5] + matched[:13] + outside))[:18]


def reader_request(packet, newtext, oldtext):
    template = packet["request"]
    (message,) = template["messages"]
    assert message["content"].count(oldtext) == 1
    return {
        **template,
        "messages": [{**message, "content": message["content"].replace(oldtext, newtext, 1)}],
    }


def mandatory_bins(pins, groups, atoms, original):
    # Required rows sharing even one original event must stay in the same position.
    parts = []
    for r in pins:
        source_ids = set(atoms[r]["ids"])
        joined = {r}
        for members, ids in parts[:]:
            if ids & source_ids:
                parts.remove((members, ids))
                joined |= members
                source_ids |= ids
        parts.append((joined, source_ids))
    components = [c for c, _ in parts]
    allowed = [set(g) for g in groups]

    def legal(s):
        return len(s) == 1 or any(s <= g for g in allowed)

    for c in components:
        if not legal(c):
            return None, dict(
                reason="required source collision without a common complement", refs=sorted(c)
            )
    # First try to keep original members at their original positions.
    bins = []
    for c in sorted(components, key=lambda c: -max(len(c & s) for s in original)):
        places = [i for i, s in enumerate(bins) if legal(c | s)]

        def affinity(combined):
            return max(len(s & combined) for s in original)

        if places:
            best = max(
                places, key=lambda i: (affinity(bins[i] | c) - affinity(bins[i]), len(bins[i]), -i)
            )
            bins[best] |= c
        else:
            bins.append(set(c))
    if len(bins) <= 15:
        return bins, None
    # Exact minimum-position cover for contention. All unassigned components that
    # fit the same real complement can share its position without excluding any other.
    masks = {sum(1 << i for i, c in enumerate(components) if c <= g) for g in allowed}
    masks.update(1 << i for i in range(len(components)))
    masks.discard(0)
    opts = [[m for m in sorted(masks) if m & (1 << i)] for i in range(len(components))]

    @lru_cache(None)
    def cover(todo):
        if not todo:
            return ()
        pivot = min(
            (i for i in range(len(components)) if todo & (1 << i)), key=lambda i: len(opts[i])
        )
        choices = sorted({m & todo for m in opts[pivot]}, key=lambda m: (-m.bit_count(), m))
        best = None
        for m in choices:
            tail = cover(todo ^ m)
            proposal = (m, *tail)
            if best is None or len(proposal) < len(best):
                best = proposal
        return best

    layout = cover((1 << len(components)) - 1)
    if len(layout) > 15:
        return None, dict(
            reason="minimum required positions exceeds 15", minimum_positions=len(layout)
        )
    return [
        set.union(*(c for i, c in enumerate(components) if mask & (1 << i))) for mask in layout
    ], None


def pack_locked(base, group_rows, atoms, caps, found, anchors):
    old = base["slots"]
    oldtext = make_context(old, atoms)
    flat = [r for s in old for r in s]
    orig = [set(s) for s in old]
    oldset = set(flat)
    protected = sorted(set(base["rank"]["reserved"]) & oldset)
    mandatory = list(dict.fromkeys([*protected, *anchors, *found]))
    pins = set(mandatory)
    order = {r: i for i, r in enumerate(base["rank"]["ranked"])}
    assert pins <= order.keys()
    groups = [set(g) for g in group_rows]

    def output(slots, failure=None):
        refs = [r for s in slots for r in s]
        assert len(slots) == 15 and all(slots) and len(set(refs)) == len(refs)
        assert all(len(s) == 1 or any(set(s) <= g for g in groups) for s in slots)
        ids = [{e for r in s for e in atoms[r]["ids"]} for s in slots]
        assert all(x.isdisjoint(y) for x, y in combinations(ids, 2))
        text = make_context(slots, atoms)
        body = reader_request(base, text, oldtext)
        cost, full = tokens(text), tokens(body["messages"][0]["content"])
        assert cost <= caps["cap"] and full <= caps["full_cap"]
        if failure:
            assert slots == old
        else:
            assert pins <= set(refs)
        return dict(
            slots=slots,
            request=body,
            key=digest(body),
            sources=sorted(set.union(*ids)),
            mandatory=mandatory,
            found=found,
            anchors=anchors,
            conflict=failure,
            added=sorted(set(refs) - oldset),
            removed=sorted(oldset - set(refs)),
            evidence_tokens=cost,
            prompt_tokens=full,
        )

    if not found:
        return output(old)
    bins, conflict = mandatory_bins(mandatory, groups, atoms, orig)
    if conflict:
        return output(old, conflict)
    source_pin = {e: r for r in pins for e in atoms[r]["ids"]}

    def keep(i, required):
        pinned_ids = {e for r in required for e in atoms[r]["ids"]}
        options = [
            r
            for r in old[i]
            if r not in pins
            and not any(e in source_pin and e not in pinned_ids for e in atoms[r]["ids"])
        ]
        if len(required | set(options)) <= 1 or not required:
            return options
        candidates = [[r for r in options if r in g] for g in groups if required <= g]
        return max(candidates, key=lambda rs: (len(rs), -sum(order[r] for r in rs)), default=[])

    # Assign lock sets to compatible original positions; exact members take priority,
    # then retain as much of the original position as possible.
    available = set(range(15))
    bins = list(bins)
    placements = {}
    while bins:

        def quality(bi, i):
            b = bins[bi]
            retained = keep(i, b)
            return (
                len(orig[i] & b),
                len(retained),
                -sum(1 / (1 + order[r]) for r in orig[i] - b - set(retained)),
                -bi,
                -i,
            )

        bi, i = max(
            ((j, i) for j in range(len(bins)) for i in sorted(available)),
            key=lambda pair: quality(*pair),
        )
        placements[i] = bins.pop(bi)
        available.remove(i)
    slots = []
    for i in range(15):
        b = placements.get(i, set())
        held = set(keep(i, b)) | b
        slots.append(
            [r for r in old[i] if r in held] + sorted(held - orig[i], key=order.__getitem__)
        )
    ids = {e for s in slots for r in s for e in atoms[r]["ids"]}
    for i, s in enumerate(slots):
        if not s:
            r = next(
                (v for v in [*flat, *base["rank"]["ranked"]] if ids.isdisjoint(atoms[v]["ids"])),
                None,
            )
            assert r is not None
            s.append(r)
            ids.update(atoms[r]["ids"])

    def over():
        text = make_context(slots, atoms)
        return (
            tokens(text) > caps["cap"]
            or tokens(reader_request(base, text, oldtext)["messages"][0]["content"])
            > caps["full_cap"]
        )

    while over():
        removable = [
            (order[r], i, r) for i, s in enumerate(slots) for r in s if len(s) > 1 and r not in pins
        ]
        if removable:
            _, i, r = max(removable)
            slots[i].remove(r)
            continue
        singles = [i for i, s in enumerate(slots) if len(s) == 1 and s[0] not in pins]
        if not singles:
            return output(old, dict(reason="required layout exceeds token cap"))
        # Split a required group into an optional position to save group overhead or
        # replace its optional singleton with a shorter source-disjoint filler.
        current_cost = tokens(make_context(slots, atoms))
        best_saving = 0
        choice = None
        for i in singles:
            others = {e for j, s in enumerate(slots) if j != i for r in s for e in atoms[r]["ids"]}
            candidates = [r for r in order if others.isdisjoint(atoms[r]["ids"])]
            shortest = min(candidates, key=lambda r: (tokens(make_context([[r]], atoms)), order[r]))
            options = [(i, [shortest], None, None)]
            for j, s in enumerate(slots):
                if len(s) < 2:
                    continue
                for r in s:
                    if set(atoms[r]["ids"]).isdisjoint(
                        {e for x in s if x != r for e in atoms[x]["ids"]}
                    ):
                        options.append((i, [r], j, [x for x in s if x != r]))
            for idx, repl, j, rest in options:
                trial = list(slots)
                trial[idx] = repl
                if j is not None:
                    trial[j] = rest
                saving = current_cost - tokens(make_context(trial, atoms))
                if saving > best_saving:
                    choice, best_saving = trial, saving
        if choice is None:
            return output(old, dict(reason="could not fit required rows within token caps"))
        slots = choice
    return output(slots)


def pack(base, groups, atoms, caps, found, identified):
    # New evidence and the original verified reservations take precedence. Preserve
    # its connecting old rows when possible, without using them to veto new evidence.
    def attempt(locked):
        return pack_locked(base, groups, atoms, caps, found, locked)

    full = attempt(identified)
    if not full["conflict"] or not identified:
        full["identified_anchors"] = identified
        return full
    best = attempt([])
    if not best["conflict"]:
        locked = []
        rank = {r: i for i, r in enumerate(base["rank"]["ranked"])}
        for r in sorted(identified, key=rank.__getitem__):
            present = any(r in s for s in best["slots"])
            if present:
                locked.append(r)
                continue
            trial = attempt([*locked, r])
            if not trial["conflict"]:
                locked.append(r)
                best = trial
        best["anchors"] = locked
        best["mandatory"] = list(dict.fromkeys([*best["mandatory"], *locked]))
    best["identified_anchors"] = identified
    best["all_anchors_conflict"] = full["conflict"]
    return best


def prepare_review(d, base, atoms):
    state = d["body"]["state"]
    hints = [t["name"] for t in state.get("query_target", {}).get("targets", [])] + [
        state.get("evidence_lookup", {}).get("entity")
    ]
    current = [r for s in base["slots"] for r in s]
    candidates = shortlist(base["rank"]["ranked"], set(current), hints, atoms)
    outside = {f"N{i}": r for i, r in enumerate(candidates, 1)}
    inside = {f"A{i}": r for i, r in enumerate(current, 1)}

    def show(r):
        a = atoms[r]
        return dict(text=a["text"], date=a["time"], source=a["ids"], provenance=a["provenance"])

    state = dict(
        question=state["question"],
        current={k: show(r) for k, r in inside.items()},
        found={k: show(r) for k, r in outside.items()},
        reviewer_guidance=(
            "Read the original question and the actual dated records. Identify ALL distinct, sourced missing "
            "facts useful to answering it. A row can establish an intermediate link, an exception, a different "
            "required item or a necessary qualification; it need not yield a complete answer on its own. "
            "Judge related rows jointly. A record merely about the same topic or a different object or "
            "period with no evidentiary link is insufficient. Mark all qualifying rows independently. "
            "Ignore space, candidate rank and the cost of replacing anything."
        ),
    )
    questions = {}
    for k in outside:
        questions[k] = dict(
            type="choice",
            instructions=f"Apply state.reviewer_guidance to state.found.{k} with all other rows in view. Is this a needed piece of evidence missing from current?",
            criteria={
                "include": "Adds a concrete relevant fact directly or as a premise together with other supplied rows.",
                "skip": "Already established with adequate detail, unsupported, or no concrete link to the answer.",
            },
        )
    for k in inside:
        questions[k] = dict(
            type="choice",
            instructions=f"Apply state.reviewer_guidance. Is current row {k} a connecting premise for a needed found row, linking that row to the actual question, object, date or applicability?",
            criteria={
                "anchor": "This current fact supplies an identifiable factual link to a needed new row.",
                "ordinary": "No such specific link. Handle its relevance using the original ranking.",
            },
        )
    body = dict(model=d["body"]["model"], state=state, questions=questions)
    return dict(body=body, inside=inside, outside=outside)


def check_packet(p, groups, atoms, cap):
    slots = p["slots"]
    refs = [r for s in slots for r in s]
    source_sets = [{e for r in s for e in atoms[r]["ids"]} for s in slots]
    assert len(slots) == 15 and all(slots) and len(refs) == len(set(refs))
    assert all(len(s) == 1 or any(set(s) <= set(g) for g in groups) for s in slots)
    assert all(a.isdisjoint(b) for a, b in combinations(source_sets, 2))
    assert sorted(set.union(*source_sets)) == p["sources"]
    assert tokens(make_context(slots, atoms)) == p["evidence_tokens"] <= cap["cap"]
    assert (
        tokens(p["request"]["messages"][0]["content"])
        == p["prompt_tokens"]
        <= cap["prompt_tokens_cap"]
    )
    assert digest(p["request"]) == p["key"]
