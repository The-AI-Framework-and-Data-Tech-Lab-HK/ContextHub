"""MEME Responses reader and official pre/post judge with request-matched replay."""

import json
import time
import httpx
from integrations.memebench.memory_research.official import load_official

from .transport import read, save

MODEL = "gpt-6-luna"
ENDPOINT = "https://api.openai.com/v1/responses"


class Responses:
    def __init__(self, client, live):
        self.client = client
        self.live = live

    def send(self, directory, label, body):
        directory.mkdir(parents=True, exist_ok=True)
        request = directory / (label + ".request.json")
        accepted = directory / (label + ".accepted.json")
        if request.exists():
            if read(request) != body:
                raise ValueError(f"Saved request differs: {request}")
            if accepted.exists():
                return read(accepted)
        if not self.live:
            raise FileNotFoundError(f"Missing response to {label} in {directory}")
        save(request, body)
        for attempt in range(3):
            try:
                response = self.client.post(ENDPOINT, json=body)
                response.raise_for_status()
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if attempt == 2 or (
                    isinstance(exc, httpx.HTTPStatusError)
                    and exc.response.status_code not in {408, 429}
                    and exc.response.status_code < 500
                ):
                    raise
                time.sleep(2 ** (attempt + 1))
                continue
            value = response.json()
            if value.get("status") != "completed":
                raise ValueError(f"Incomplete Responses result for {label}")
            save(accepted, value)
            return value


def output_text(data):
    text = "".join(
        c.get("text", "")
        for item in data["output"]
        if item["type"] == "message"
        for c in item.get("content", [])
        if c["type"] == "output_text"
    ).strip()
    assert text, "Empty or refused response"
    return text


def request_body(messages, effort, **extra):
    return {
        "model": MODEL,
        "input": messages,
        "reasoning": {"effort": effort},
        "max_output_tokens": 8192,
        "store": False,
        "service_tier": "default",
        **extra,
    }


def item_pass(row):
    return (
        row.get("pass_type") == "real"
        if row["task_type"].split(" (")[0] in ("Cas", "Del", "Abs")
        else row.get("u_pass") is True
    )


def score_meme(api, dest, raw, official_judge):
    answer_set = "shared"
    cls, assemble = load_official(official_judge)
    verdicts = {}
    for phase in ("before", "after"):
        for row in raw[phase + "_answers"]:
            qid = row["question_id"]
            task = row["task_type"].split(" (")[0]
            if phase == "before" and task == "ER":
                continue
            class Judge(cls):
                def _call(self, prompt):
                    for attempt in range(3):
                        result = api.send(
                            dest / "wire" / qid,
                            f"judge-{answer_set}-{attempt}",
                            request_body(
                                [{"role": "user", "content": prompt}],
                                "low",
                                text={"format": {"type": "json_object"}},
                            ),
                        )
                        text = output_text(result)
                        try:
                            value = json.loads(text)
                            assert isinstance(value.get("reason"), str)
                            if task == "Agg":
                                assert len(value["results"]) == len(row["entity_values"])
                                assert all(type(v["present"]) is bool for v in value["results"])
                            else:
                                assert type(value["correct"]) is bool
                            return value
                        except (ValueError, TypeError, KeyError, AssertionError):
                            if attempt == 2:
                                raise
                    raise AssertionError("unreachable")

            judge = Judge(None, model=MODEL)
            if task == "Agg":
                verdict = judge.u_check_multi(
                    question=row["question"],
                    entity_values=row["entity_values"],
                    agent_answer=row["agent_answer"],
                    phase=phase,
                )
            else:
                entity = next(iter(row["entity_values"]))
                verdict = judge.u_check(
                    question=row["question"],
                    entity=entity,
                    gold_value=row["entity_values"][entity],
                    agent_answer=row["agent_answer"],
                    task_type=row["task_type"],
                    phase=phase,
                )
            verdicts[(phase, row["question"])] = verdict

    class Replay(cls):
        def u_check(self, *, phase, question, **kwargs):
            return verdicts[(phase, question)]

        def u_check_multi(self, **kwargs):
            return self.u_check(**kwargs)

    scored = assemble(raw, Replay(None), max_workers=1)
    scored["before_er_diagnostics"] = [
        cls(None).u_check(
            question=q["question"],
            entity=next(iter(q["entity_values"])),
            gold_value=next(iter(q["entity_values"].values())),
            agent_answer=q["agent_answer"],
            task_type="ER",
            phase="before",
        )
        for q in raw["before_answers"]
        if q["task_type"].split(" (")[0] == "ER"
    ]
    save(dest / f"{answer_set}-luna-scores.json", scored)
    return scored
