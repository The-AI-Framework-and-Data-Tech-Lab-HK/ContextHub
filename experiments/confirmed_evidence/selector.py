"""Confirmed-evidence selection for either benchmark's frozen retrieval inputs."""

from copy import deepcopy
import json
from math import inf


RAW_FORMAT = (" E labels are original activity-log events, in the format time | source | original text."
              " Memory defaults and overrides apply only to M labels.")


class ReaderBudgetExceeded(Exception):
    """The 15 required positions still exceed the reference budget after trimming peers."""


class InsufficientPositions(Exception):
    """The ranked candidates cannot fill 15 positions under the source and grouping rules."""


def memory_candidates(combined):
    data = deepcopy(combined)
    state = data["body"]["state"]
    assert state["memory_format"].endswith(RAW_FORMAT)
    state["memory_format"] = state["memory_format"].removesuffix(RAW_FORMAT)
    del data["bm25_sessions"]
    for label, ref in combined["refs"].items():
        if ref.startswith("raw:"):
            del data["refs"][label], state["memories"][label], data["body"]["questions"][label]
    return data


def initial_packet(policy, pack_slots, data, ranking, atoms, cap, reference):
    order = list(dict.fromkeys(ranking["reserved"] + ranking["ranked"]))
    priority = {ref: i for i, ref in enumerate(order)}
    template = cap["template"]["messages"][0]["content"]
    assert reference and template.count(reference) == 1
    prefix, suffix = template.split(reference)
    eligible = order
    while True:
        refs = set(eligible)
        groups = {frozenset(group).intersection(refs) for group in data["groups"]}
        slots = pack_slots(eligible, {group for group in groups if len(group) >= 2})
        if len(slots) < 15:
            raise InsufficientPositions(f"Only {len(slots)} positions remain")
        position = {ref: i for i, ref in enumerate(eligible)}
        peers = sorted(((position[ref], i, ref) for i, slot in enumerate(slots)
                        for ref in slot[1:] if position[ref] >= 15), reverse=True)
        evidence = policy.make_context(slots, atoms)
        def fits():
            return (policy.tokens(evidence) <= cap["cap"]
                    and policy.tokens(prefix + evidence + suffix) <= cap["prompt_tokens_cap"])
        for _, i, ref in peers:
            if fits():
                break
            slots[i].remove(ref)
            evidence = policy.make_context(slots, atoms)
        if not fits():
            raise ReaderBudgetExceeded()
        duplicates = set(policy.collisions(slots, priority, atoms))
        if not duplicates:
            break
        eligible = [ref for ref in eligible if ref not in duplicates]
    prompt = prefix + evidence + suffix
    request = policy.answer_body(prompt)
    return dict(slots=slots, rank=ranking, key=policy.digest(request), request=request,
                evidence_tokens=policy.tokens(evidence), prompt_tokens=policy.tokens(prompt),
                sources=sorted({e for slot in slots for ref in slot for e in atoms[ref]["ids"]}))


async def select_question(policy, pack_slots, combined, atoms, cap, ask):
    """Apply the same two overflow triggers before review. ask returns validated Jev decisions."""
    async def rank(data, stage):
        answers = await ask(stage, data["body"])
        return policy.ranked(data["body"], data["refs"], data["scores"], answers)

    # The frozen template contains the original reference text. Keep its numerical
    # caps, but measure every new packet with the state visible to this question.
    reference = policy.make_context(cap["refs"], atoms)
    rule_states = {
        combined["refs"][label]: metadata["affected_fact_states"]
        for label, metadata in combined["body"]["state"].get("memory_overrides", {}).items()
        if metadata.get("affected_fact_states")
    }
    reader_atoms = atoms.copy()
    for ref, states in rule_states.items():
        text = atoms[ref]["text"] + "\naffected_fact_states: " + json.dumps(states, ensure_ascii=False)
        reader_atoms[ref] = dict(atoms[ref], text=text)

    data = combined
    route = "strict"
    try:
        ranking = await rank(data, "strict_rank")
    except OverflowError as exc:
        if str(exc) != "Jev full-state token limit":
            raise
        route = "rank_input_overflow"
    else:
        try:
            base = initial_packet(policy, pack_slots, data, ranking, reader_atoms, cap, reference)
        except ReaderBudgetExceeded:
            route = "initial_budget_overflow"

    if route != "strict":
        data = memory_candidates(combined)
        cap = dict(cap, cap=inf, prompt_tokens_cap=inf)
        ranking = await rank(data, "memory_rank")
        base = initial_packet(policy, pack_slots, data, ranking, reader_atoms, cap, reference)

    policy.check_packet(base, data["groups"], reader_atoms, cap)
    review = policy.prepare_review(data, base, atoms)
    for labels, records in (("inside", "current"), ("outside", "found")):
        for label, ref in review[labels].items():
            if ref in rule_states:
                review["body"]["state"][records][label]["affected_fact_states"] = rule_states[ref]
    decisions = await ask("strict_review" if route == "strict" else "memory_review", review["body"])
    found = [ref for label, ref in review["outside"].items() if decisions[label]["choice"] == "include"]
    anchors = [ref for label, ref in review["inside"].items() if decisions[label]["choice"] == "anchor"]
    packet = policy.pack(base, data["groups"], reader_atoms, dict(cap=cap["cap"], full_cap=cap["prompt_tokens_cap"]),
                         found, anchors if found else [])
    policy.check_packet(packet, data["groups"], reader_atoms, cap)
    return dict(route=route, candidates=data, initial=base, review=review, packet=packet)
