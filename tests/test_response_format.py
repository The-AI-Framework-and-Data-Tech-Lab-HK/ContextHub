"""Shared JSON response conversion regressions, independent of session research."""
import pytest

from contexthub.llm.response_format import unwrap_think_json
from contexthub.llm.retry_policy import ResponseParseError
from contexthub.models.knowledge import text_hash


@pytest.mark.parametrize('text',[
    '<think>unfinished {"supported":true}', '<think>nested <think>x</think>{}',
    '<think>x</think>prefix {}', '<think>x</think>{} suffix', '<think>x</think>{}{}',
    '<think>x</think>```json\n{}\n```', '<think>x</think>', '<think>x</think>[]',
    '<think>x</think><think>again</think>{}',
])
def test_does_not_salvage_incomplete_or_arbitrary_json(text):
    with pytest.raises(ResponseParseError):unwrap_think_json(text)


@pytest.mark.parametrize('text',['prefix <think>x</think>{}', 'prose {}', '{"text":"<think>literal</think>"}'])
def test_non_prefix_content_is_not_rewritten(text):
    assert unwrap_think_json(text)==(text,None)


def test_single_complete_prefix_whitespace_and_json_string_braces():
    raw=' \n<think>reason with {} braces</think>\n {"text":"} {"} \n'
    text,conversion=unwrap_think_json(raw)
    assert text=='{"text":"} {"}' and conversion.original_sha256==text_hash(raw)
