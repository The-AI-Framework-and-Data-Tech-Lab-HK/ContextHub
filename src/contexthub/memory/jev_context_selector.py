"""Judge evidence usefulness, then select unchanged memories under one budget."""

from contexthub.llm.jev_client import JEV_MODEL
from .contracts import ref_of


class JevContextSelector:
    MAX_ITEMS = 15
    MIN_USEFULNESS = 0.5

    def __init__(self, client, *, retry, price=None):
        self.client, self.retry, self.price = client, retry, price

    async def select(self, question, hits, context, *, purpose):
        if not hits:
            return []
        # Opaque local labels; neither retrieval ranks nor benchmark labels enter JEV.
        candidates = sorted(hits, key=lambda hit: ref_of(hit.memory))
        labels = {f"M{i}": hit for i, hit in enumerate(candidates, 1)}
        payload = {
            "model": JEV_MODEL,
            "state": {
                "policy": context.store.prompts.text("context_selection_jev"),
                "question": question,
                "memories": {
                    label: {**{key: hit.memory[key] for key in
                               ("text", "type", "status", "temporal_scope")},
                            **({"affected_fact_states": hit.memory["affected_fact_states"]}
                               if "affected_fact_states" in hit.memory else {})}
                    for label, hit in labels.items()
                },
            },
            "questions": {
                label: {
                    "type": "noul",
                    "instructions": (
                        "Apply state.policy to state.question and state.memories. "
                        f"Does memory {label} provide useful evidence for answering "
                        "the question, by itself or together with other supplied memories?"
                    ),
                }
                for label in labels
            },
        }
        await context.store.record(context, "context_selection.input", {
            "request": payload, "purpose": purpose,
            "reference_map": {label: ref_of(hit.memory) for label, hit in labels.items()},
            "max_items": self.MAX_ITEMS, "min_usefulness": self.MIN_USEFULNESS,
        })
        call = context.make("context_selection", {"request": payload}, self.retry, price=self.price)
        answers = await self.client.evaluate(payload, call=call)
        ranked = sorted(labels, key=lambda label: (
            -answers[label]["noul"], -labels[label].score, ref_of(labels[label].memory),
        ))
        selected = [label for label in ranked
                    if answers[label]["noul"] >= self.MIN_USEFULNESS][:self.MAX_ITEMS]
        await context.store.record(context, "context_selection.output", {
            "call_id": str(call.identity.call_id), "answers": answers,
            "ranked_refs": [ref_of(labels[label].memory) for label in ranked],
            "selected_refs": [ref_of(labels[label].memory) for label in selected],
        })
        return [labels[label] for label in selected]
