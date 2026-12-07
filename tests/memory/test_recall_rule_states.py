"""Offline replay of real MEME evidence; recorded probabilities are not new scores."""
import copy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from contexthub.memory.context import ContextBuilder
from contexthub.memory.contracts import ref_of
from contexthub.memory.jev_context_selector import JevContextSelector
from contexthub.memory.prompts_config import PromptSet
from contexthub.memory.retriever import SearchHit, answer_purpose
from .helpers import add, row, session

FIXTURES = json.loads((Path(__file__).parent / 'fixtures/meme32k_recall_rule_states.json').read_text())


@pytest.mark.parametrize('case', FIXTURES['er'], ids=lambda c: c['case'])
@pytest.mark.asyncio
async def test_real_er_questions_use_history(case):
    # Actual ContextBuilder dispatch, before any embedding or judgment request.
    retriever = SimpleNamespace(search=AsyncMock(return_value=[]))
    builder = ContextBuilder(None, retriever)
    result = await builder.select(case['question'], SimpleNamespace(session_seq=25))
    assert result.mode == 'history'
    assert retriever.search.await_args.kwargs['purpose'] == 'history'
    assert all(r['temporal_scope'] == 'historical' and r['status'] == 'fresh'
               for r in case['targets'])


@pytest.mark.parametrize('question,expected', [
    ('Please reproduce the passage verbatim.', 'history'),
    ('Could you repeat the message word for word?', 'history'),
    ('Quote the exact text I provided.', 'history'),
    ('请逐字复述我发过的日志。', 'history'),
    ('请引用那段原文。', 'history'),
    ('What is the current error rate?', 'answer'),
    ('What is the exact current medication?', 'answer'),
    ('If a client requests a verbatim quote, what policy applies?', 'policy'),
    ('List sprint deadlines from earliest to latest.', 'history'),
])
def test_recall_is_intent_not_benchmark_label(question, expected):
    assert answer_purpose(question) == expected


@pytest.mark.parametrize('case', FIXTURES['rules'], ids=lambda c: c['case']+'-'+c['question'])
@pytest.mark.asyncio
async def test_real_abs_rule_states_reach_selection_and_rendering(case):
    candidates = copy.deepcopy(case['candidates'])
    endpoints = case['endpoints']
    latest = {}
    for r in endpoints:
        if r['temporal_scope'] == 'current' and r['version'] > latest.get(r['memory_id'], {}).get('version', 0):
            latest[r['memory_id']] = r
    store = SimpleNamespace(current_rows=AsyncMock(return_value=list(latest.values())),
                            record=AsyncMock(), prompts=PromptSet())
    requests = []

    async def evaluate(payload, *, call):
        requests.append(payload)
        return case['answers']  # Replay only: makes no prediction about new model behavior.

    selector = JevContextSelector(SimpleNamespace(evaluate=evaluate), retry=None)
    hits = [SearchHit(r, case['scores'][ref_of(r)], ('recorded',)) for r in candidates]
    retriever = SimpleNamespace(search=AsyncMock(return_value=hits))
    context = SimpleNamespace(store=store, trace='fixture', session_seq=case['through_session'],
                              make=lambda *a, **k: SimpleNamespace(identity=SimpleNamespace(call_id='replay')))
    selection = await ContextBuilder(store, retriever, selector=selector).select(case['question'], context)
    assert len(requests) == 1
    assert len(selection.materials) <= 15
    assert [m['ref'] for m in selection.materials] == case['selected_refs']
    assert candidates == case['candidates']  # No mutation of stored statements/bindings.
    rendered = json.loads(selection.rendered)
    assert rendered['conditional_rules']
    states = [s for rule in rendered['conditional_rules'] for s in rule.get('affected_fact_states', [])]
    assert states
    assert all(s['status'] == 'stale' for s in states)
    assert any(s['text'] in case['expected_stale_texts'] for s in states)
    supplied = requests[0]['state']['memories']
    for material in selection.materials:
        if 'affected_fact_states' in material:
            assert any(m.get('affected_fact_states') == material['affected_fact_states']
                       for m in supplied.values())
    store.current_rows.assert_awaited_once()
    assert store.current_rows.await_args.kwargs == {'through_session': case['through_session']}
    retriever.search.assert_awaited_once()
    # Whole-rule character budget includes its attached state, without truncating text.
    short = await ContextBuilder(store, retriever, selector=selector).select(
        case['question'], context, max_chars=100)
    assert short.budget_exhausted and not short.materials


@pytest.mark.asyncio
async def test_latest_endpoint_states_are_scoped_and_do_not_disclose_deleted_or_future(env):
    c1 = await session(env, 1)
    stale = await add(env, c1, 'The old endpoint is obsolete.', status='stale')
    deleted = await add(env, c1, 'Deleted secret.', status='deleted')
    invalid = await add(env, c1, 'Invalid secret.', status='stale')
    async with env.store.pool.acquire() as conn:
        await env.executor.mutate(invalid, {'invalidated': True}, c1, conn)
    fresh = await add(env, c1, 'A valid endpoint.')
    rule = await add(env, c1, 'If the provider changes, then the endpoint changes.', type='rule')
    rr = await row(env, rule)
    ids = [(await row(env, ref))['memory_id'] for ref in [stale, deleted, invalid, fresh]]
    rr['affected_matter_ids'] = ids
    c2 = await session(env, 2)
    future = await add(env, c2, 'Future secret.', status='stale')
    rr['affected_matter_ids'].append((await row(env, future))['memory_id'])
    other_trace = env.trace.model_copy(update={'namespace': 'other-case'})
    other = SimpleNamespace(**{**vars(env), 'trace': other_trace,
                               'context': replace(env.context, trace=other_trace)})
    other_c = await session(other, 1)
    foreign = await add(other, other_c, 'Another case secret.', status='stale')
    rr['affected_matter_ids'].append((await row(other, foreign))['memory_id'])
    hits = [SearchHit(rr, 1, ('text',))]
    builder = ContextBuilder(env.store, SimpleNamespace(search=AsyncMock(return_value=hits)))
    result = await builder.select('What is the endpoint?', c1)
    assert result.materials[0]['affected_fact_states'] == [
        {'text': 'The old endpoint is obsolete.', 'status': 'stale', 'status_reason': (await row(env, stale))['status_reason']}
    ]
    assert all(secret not in result.rendered for secret in ['Deleted secret', 'Invalid secret', 'Future secret', 'Another case secret', 'A valid endpoint'])
    history = await builder.select('What was it previously?', c1)
    assert 'affected_fact_states' not in history.materials[0]
    # Cutoff is applied before latest-version selection, not after it.
    async with env.store.pool.acquire() as conn:
        await conn.execute('INSERT INTO memories SELECT tenant_id,namespace,owner_id,memory_id,version+1,text,type,origin,status,temporal_scope,accepted,invalidated,basis_refs,condition_matter_ids,affected_matter_ids,status_reason,2,timestamp,entities,topics,search_vector,memory_embedding FROM memories WHERE tenant_id=$1 AND memory_id=$2', env.trace.tenant_id, ids[0])
    assert (await env.store.current_rows(env.trace, [ids[0]], through_session=1))[0]['version'] == 1
    assert (await env.store.current_rows(env.trace, [ids[0]], through_session=2))[0]['version'] == 2
    async with env.store.pool.acquire() as conn:
        await conn.execute("UPDATE memories SET status='fresh',text='Repaired endpoint' WHERE tenant_id=$1 AND memory_id=$2 AND version=2", env.trace.tenant_id, ids[0])
    rr['affected_matter_ids'] = [ids[0]]
    repaired = await builder.select('What is the endpoint?', c2)
    assert 'affected_fact_states' not in repaired.materials[0]


@pytest.mark.asyncio
async def test_real_er_targets_pass_history_sql_but_not_current_sql(env):
    c = await session(env, 1)
    targets = []
    for case in FIXTURES['er']:
        for target in case['targets']:
            targets.append(await add(env, c, target['text'], scope='historical'))
    removed = await add(env, c, 'Deleted historical secret', scope='historical', status='deleted')
    invalid = await add(env, c, 'Invalid historical secret', scope='historical')
    async with env.store.pool.acquire() as conn:
        await env.executor.mutate(invalid, {'invalidated': True}, c, conn)
    c2 = await session(env, 2)
    future = await add(env, c2, 'Future historical secret', scope='historical')
    history = {ref_of(r) for r in await env.retriever.current(env.trace, 1, purpose='history')}
    current = {ref_of(r) for r in await env.retriever.current(env.trace, 1, purpose='answer')}
    assert set(targets) <= history and not set(targets) & current
    assert not {removed, invalid, future} & history
