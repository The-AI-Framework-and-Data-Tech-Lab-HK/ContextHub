"""Resolve the subject of a question from eligible facts before evidence selection."""

import json
from typing import Annotated

from pydantic import Field, StringConstraints

from .contracts import Contract
from .model_io import OutputValidationFailed, validated_completion


Phrase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Target(Contract):
    name: Phrase
    basis: list[str] = Field(min_length=1)


class QueryTarget(Contract):
    targets: list[Target]
    evidence_needed: list[Phrase] = Field(min_length=1)


class LookupRequest(Contract):
    anchor: str
    entity: Phrase
    relation: Phrase


class LookupDecision(Contract):
    lookup: LookupRequest | None


class QueryTargetResolver:
    def __init__(self, chat, *, retry):
        self.chat, self.retry = chat, retry

    async def resolve(self, question, memories, context):
        facts = {
            label: memory
            for label, memory in memories.items()
            if memory["type"] == "fact"
        }
        request = {"question": question, "facts": facts}

        def validate(raw):
            hint = QueryTarget.model_validate_json(raw)
            for target in hint.targets:
                if not set(target.basis) <= facts.keys():
                    raise ValueError("Use only supplied fact labels in basis")
                if not any(
                    target.name.casefold() in facts[m]["text"].casefold()
                    for m in target.basis
                ):
                    raise ValueError("Copy each target name from its cited facts")
            return hint.model_dump()

        try:
            return await validated_completion(
                self.chat,
                context,
                stage="query_target",
                log_stage="query_target",
                rendered=context.store.prompts.text("query_target")
                + "\n"
                + json.dumps(request, ensure_ascii=False),
                retry=self.retry,
                price=None,
                validate=validate,
            )
        except OutputValidationFailed:
            # The recorded attempts explain why selection proceeds without a hint.
            return None

    async def plan_lookup(self, question, hint, facts, context):
        request = {"question": question, "query_target": hint, "anchor_facts": facts}

        def validate(raw):
            lookup = LookupDecision.model_validate_json(raw).lookup
            if lookup is not None and (
                lookup.anchor not in facts
                or lookup.entity.casefold() not in facts[lookup.anchor].casefold()
            ):
                raise ValueError(
                    "Copy the entity from the text of a supplied anchor fact"
                )
            return lookup

        try:
            return await validated_completion(
                self.chat,
                context,
                stage="evidence_lookup",
                log_stage="evidence_lookup",
                rendered=context.store.prompts.text("evidence_lookup")
                + "\n"
                + json.dumps(request, ensure_ascii=False),
                retry=self.retry,
                price=None,
                validate=validate,
            )
        except OutputValidationFailed:
            return None
