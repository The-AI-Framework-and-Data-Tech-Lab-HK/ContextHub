"""Extract facts and structured rules independently after JEV sentence screening."""

from dataclasses import replace
import json
import re

from .code_regions import code_regions
from .contracts import RuleParts
from .extractor import Extractor
from .jev_candidate_gate import rule_candidates
from .schemas import ExtractedItem, ExtractedRule, normalize_topics

FENCE = re.compile(r"```(?:json)?[ \t]*\r?\n(.*)\r?\n```", re.I | re.S)
VERBATIM = re.compile(r"word for word|verbatim|exact (?:quote|wording|text|log)", re.I)
CONDITIONAL = re.compile(r"(?:;|[—–])\s*(?=if\b)", re.I)
FUTURE_IF = re.compile(
    r"^(?:I|we)(?:['’]ll| will)\s+(?:contact|call|notify|switch|use|visit|move|go)\b[^,;.!?]+\bif\b",
    re.I,
)


CONSEQUENCE = re.compile(
    r"^\s*(?:then|contact|call|notify|switch|use|take)\b|\b(?:will|would|must|may|should|might|could|changes?)\b",
    re.I,
)
QUOTE_REQUEST = re.compile(
    r'\b(?:remember|retain|save|memorize)\b[^:\n]*?(?:word for word|verbatim)\s*:\s*["“](.+)["”]',
    re.I | re.S,
)

# Keep the editing instruction and any separate user statement outside a
# delimited passage. The pasted document and the reply editing it are work product.
EDIT_INTRO = re.compile(
    r"(?:^|[.!?]\s+)(?:(?:and|please|can you|could you|would you|I want you to)\s+)*"
    r"(?:summari[sz]e|rewrite|rephrase|reword|proofread|polish|revise)\s+"
    r"(?:this|that|it|the (?:following|text|paragraph|draft)|my (?:draft|email))\b"
    r"|\b(?:writing style\b[^:\n]{0,80}\b(?:sample|example)|(?:sample|example)\b[^:\n]{0,80}\bwriting style)\b"
    r"|\bfor the (?:below|following) (?:text|language|paragraph)\b",
    re.I,
)
EDIT_PREVIOUS = re.compile(r"^(?:please\s+)?revise\s*(?:again\b|,|$)", re.I)
EDIT_FOLLOWUP = re.compile(
    r"^(?:please\s+)?(?:do the same\b|make it (?:more |less )?(?:simple|simpler|concise|shorter)\b"
    r"|(?:can you )?explain (?:point |item |rule )?\d+\b)",
    re.I,
)


def editing_messages(messages):
    kept = []
    editing = False
    for message in messages:
        content = message["content"]
        if message["role"] == "assistant" and editing:
            continue
        if message["role"] != "user":
            kept.append(message)
            continue
        boundary = re.search(r'[:\n"“]', content)
        header = content[: boundary.start()] if boundary else content
        revise_previous = EDIT_PREVIOUS.match(header.strip())
        editing = bool(
            EDIT_INTRO.search(header)
            or revise_previous
            or (editing and EDIT_FOLLOWUP.match(header.strip()))
        )
        if revise_previous and kept and kept[-1]["role"] == "assistant":
            kept.pop()
        if editing and boundary:
            # For a quoted passage, preserve an independent assertion after the
            # closing quote. For an unquoted paste the body runs to the message end.
            body = content[boundary.start() :].lstrip(":\n \t")
            if (
                body.startswith(('"', "“"))
                and sum(body.count(c) for c in ('"', "“", "”")) == 2
            ):
                close = '"' if body[0] == '"' else "”"
                end = body.find(close, 1)
                if end >= 0:
                    header += " " + body[end + 1 :].lstrip()
            content = header.strip()
        if content:
            kept.append({**message, "content": content})
    return kept


def restore_quoted_fact(fact, user_messages):
    for number in fact.source_message_nos:
        source = user_messages.get(number, "")
        request = QUOTE_REQUEST.search(source)
        if not request or re.search(
            r"(?:\bnot|n['’]t|\bnever)\s+$", source[: request.start()], re.I
        ):
            continue
        # A single enclosing pair makes the literal boundaries unambiguous.
        if sum(source.count(mark) for mark in ('"', "“", "”")) != 2:
            continue
        passage = request[1]
        excerpts = re.findall(r'["“]([^"”]+)["”]', fact.text)
        cites_opening = (
            fact.source_message_nos == [number]
            and VERBATIM.search(fact.text)
            and any(passage.startswith(excerpt) for excerpt in excerpts)
        )
        if passage in fact.text or cites_opening:
            return replace(fact, text="Remember this word for word: " + passage)
    return fact


def simple_conditional(sentence):
    premise, comma, outcome = sentence.partition(",")
    return bool(
        comma
        and re.match(r"^if\b", premise, re.I)
        and CONSEQUENCE.search(outcome)
        and not re.search(r"\b(?:remember|recall|honest|mistaken)\b", premise, re.I)
    )


def json_body(raw):
    match = FENCE.fullmatch(raw.strip())
    return json.loads(match[1] if match else raw)


def fact_messages(messages, candidates):
    """Remove only unambiguous conditional clauses at their original message positions."""
    projected = []
    for msg in messages:
        original = msg["content"]
        text = original
        if not (
            VERBATIM.search(original)
            or code_regions(original)
            or any(mark in original for mark in ('"', "“", "”", "‘"))
            or re.search(r"(?<!\w)['’].+?['’](?!\w)", original)
        ):
            for candidate in candidates:
                if candidate["message_no"] != msg["message_no"]:
                    continue
                sentence = candidate["text"].strip()
                if not sentence or sentence not in text or sentence.endswith("?"):
                    continue
                parts = CONDITIONAL.split(sentence, maxsplit=1)
                if (
                    len(parts) == 2
                    and simple_conditional(parts[1])
                    and ";" not in parts[1]
                    and not re.search(r"\b(?:and|but|whereas)\b", parts[1], re.I)
                ):
                    text = text.replace(sentence, parts[0].rstrip() + ".")
                elif (
                    ";" not in sentence
                    and not re.search(r"\b(?:but|whereas|and)\b", sentence, re.I)
                    and (simple_conditional(sentence) or FUTURE_IF.match(sentence))
                ):
                    text = text.replace(sentence, "")
        if text.strip():
            projected.append({**msg, "content": text.strip()})
    return projected


def parse_items(raw, messages, branch):
    obj = json_body(raw)
    if (
        not isinstance(obj, dict)
        or set(obj) != {"items"}
        or not isinstance(obj["items"], list)
    ):
        raise ValueError("return a JSON object with only an items array")
    valid = {m["message_no"] for m in messages}
    fields = {"topics", "entities", "source_message_nos"}
    fields.update(("condition", "change") if branch == "rules" else ("text",))
    items = []
    for row in obj["items"]:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError(f"each item requires exactly {', '.join(sorted(fields))}")
        refs = row["source_message_nos"]
        if (
            not isinstance(refs, list)
            or not refs
            or any(type(n) is not int or n not in valid for n in refs)
        ):
            raise ValueError("cite supporting message numbers from the supplied input")
        entities = row["entities"]
        if not isinstance(entities, list) or any(
            not isinstance(v, str) for v in entities
        ):
            raise ValueError("entities must be a string array")
        common = dict(
            entities=entities,
            topics=normalize_topics(row["topics"]),
            source_message_nos=sorted(set(refs)),
            temporal_scope=None,
        )
        if branch == "rules":
            parts = RuleParts(condition=row["condition"], change=row["change"])
            items.append(
                ExtractedRule(
                    parts.render(), "rule", **common, rule_parts=parts.model_dump()
                )
            )
        else:
            if not isinstance(row["text"], str) or not row["text"].strip():
                raise ValueError("text must be a nonempty string")
            kind = "forget_request" if branch == "forgetting" else "content"
            items.append(ExtractedItem(row["text"], kind, **common))
    return items, []


class SplitExtractor(Extractor):
    async def branch(self, name, messages, extra, context):
        inputs = {"messages": messages, **extra}
        prompt = (
            context.store.prompts.text("extract_" + name).rstrip()
            + "\n"
            + json.dumps(inputs, ensure_ascii=False)
        )
        return await self.request_items(
            name, prompt, lambda raw: parse_items(raw, messages, name), context
        )

    async def accepted_rules(self, rules, candidates, messages, context):
        by_no = {m["message_no"]: m for m in messages}
        kept = []
        for rule in rules:
            refs = set(rule.source_message_nos)
            cited = [c for c in candidates if c["message_no"] in refs]
            proposals = [c for c in cited if c["role"] == "assistant"]
            decision = "keep_user_rule" if cited else "hold_no_cited_candidate"
            if proposals:
                first = min(c["message_no"] for c in proposals)
                replies = [
                    by_no[n]
                    for n in sorted(refs)
                    if n > first and by_no[n]["role"] == "user"
                ]
                decision = "hold_no_cited_later_user"
                if replies:
                    evidence = {
                        "rule": rule.rule_parts,
                        "proposals": proposals,
                        "user_replies": replies,
                    }
                    prompt = (
                        context.store.prompts.text("verify_rule_adoption").rstrip()
                        + "\n"
                        + json.dumps(evidence, ensure_ascii=False)
                    )
                    call = context.make(
                        "extraction_adoption", evidence, self.retry, price=self.price
                    )
                    raw = await self.client.complete(prompt, max_tokens=None, call=call)
                    try:
                        v = json_body(raw)
                    except ValueError:
                        v = None
                    adopted = False
                    if isinstance(v, dict) and v.get("adopted") is True:
                        proposal_no, user_no, quote = (
                            v.get("proposal_no"),
                            v.get("user_no"),
                            v.get("quote"),
                        )
                        adopted = (
                            type(proposal_no) is int
                            and type(user_no) is int
                            and user_no > proposal_no
                            and proposal_no in {c["message_no"] for c in proposals}
                            and user_no in {m["message_no"] for m in replies}
                            and isinstance(quote, str)
                            and bool(quote.strip())
                            and quote in by_no[user_no]["content"]
                        )
                    decision = (
                        "keep_verified_adoption"
                        if adopted
                        else "hold_adoption_unverified"
                    )
            await context.store.record(
                context,
                "extraction.rule_review",
                {"item": rule.__dict__, "decision": decision},
            )
            if decision.startswith("keep"):
                kept.append(rule)
        return kept

    async def extract_items(self, inputs, context):
        original = inputs["messages"]
        messages = editing_messages(original)
        candidates = inputs["accepted_candidates"]
        if messages != original:
            by_no = {m["message_no"]: m["content"] for m in messages}
            candidates = {
                kind: [
                    c
                    for c in choices
                    if c["text"].strip() in by_no.get(c["message_no"], "")
                ]
                for kind, choices in candidates.items()
            }
            await context.store.record(
                context,
                "extraction.editing_sources",
                {"messages": messages, "candidates": candidates},
            )
        forget = []
        if candidates["forget_requests"]:
            forget = await self.branch(
                "forgetting",
                messages,
                {"candidates": candidates["forget_requests"]},
                context,
            )
            allowed = {c["message_no"] for c in candidates["forget_requests"]}
            forget = [
                item for item in forget if allowed.intersection(item.source_message_nos)
            ]

        # Even an unscreened hypothetical is not by itself a current fact.
        projected = fact_messages(messages, rule_candidates(original))
        facts = []
        if projected:
            facts = await self.branch(
                "facts",
                projected,
                {
                    "forget_requests": [
                        {
                            "text": item.text,
                            "source_message_nos": item.source_message_nos,
                        }
                        for item in forget
                    ]
                },
                context,
            )
            by_number = {
                m["message_no"]: m["content"] for m in messages if m["role"] == "user"
            }
            facts = [restore_quoted_fact(fact, by_number) for fact in facts]
            scopes = await self.candidate_gate.fact_scopes(facts, messages, context)
            facts = [
                replace(item, temporal_scope=scope)
                for item, scope in zip(facts, scopes, strict=True)
            ]

        rules = []
        if candidates["rules"]:
            proposed = await self.branch(
                "rules", messages, {"candidates": candidates["rules"]}, context
            )
            rules = await self.accepted_rules(
                proposed, candidates["rules"], messages, context
            )

        # Later evidence (including adoption) determines when an item can take effect.
        # Facts in the same message may reintroduce information after an explicit removal.
        return sorted(
            [*forget, *facts, *rules], key=lambda item: max(item.source_message_nos)
        )
