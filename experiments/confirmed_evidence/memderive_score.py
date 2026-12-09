"""Delegate answer and witness evaluation to the pinned DerivEval scorer."""

import json
from memory_bench.models import Question, GroundTruth, AnswerResult
from memory_bench.benchmarks.derivemem.prompts import parse_answer
from memory_bench.scorers.derivemem import _question_metrics
from .meme_score import output_text


def measure(g, packet, response):
    if response["model"] != packet["request"]["model"]:
        raise ValueError("Reader returned a different model")
    raw = output_text(response)
    parsed = parse_answer(raw)
    m = _question_metrics(
        Question(g["query_id"], g["question"], 0, ground_truth=GroundTruth(metadata=g)),
        AnswerResult(answer=parsed, raw_response=raw),
    )
    return dict(
        correct=int(m["answer_accuracy"]),
        joint=int(m["witnessed_accuracy"]),
        prediction=json.loads(parsed),
        response_id=response["id"],
    )
