"""Offline regressions for JSON-mode requests through the shared session model client."""
import json
from uuid import uuid4

import httpx
import pytest

from contexthub.llm.chat_client import OpenAIChatClient
from contexthub.llm.request_parameters import RequestParameters
from contexthub.services.session_models import RecordedSessionModels, Extraction
from test_session_service import config


class Sink:
    def __init__(self): self.rows = []
    async def append(self, row): self.rows.append(row)
    async def records(self, account, call):
        return tuple(r for r in self.rows if r.identity.account_id == account and r.identity.call_id == call)


def parameters():
    return RequestParameters(output_limit_field='max_tokens', reasoning_effort=None,
        response_format='json_object', temperature_supported=True,
        seed=dict(support='unsupported', enabled=False, evidence_reference='offline-fixture'))


@pytest.mark.asyncio
@pytest.mark.parametrize('operation', ['extract', 'identity', 'dependency', 'generate', 'verify', 'verify_ingest'])
async def test_actual_json_mode_request_is_accepted_without_json_in_input(tmp_path, operation):
    cfg = config(tmp_path)
    cfg.models['base'] = cfg.models['base'].model_copy(update={'request_parameters': parameters()})
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        assert body['response_format'] == {'type': 'json_object'}
        # Reproduce the actual provider's admission rule, not just a prompt substring test.
        if not any('json' in m['content'].lower() for m in body['messages']):
            return httpx.Response(400, json={'error': 'messages must contain json'})
        return httpx.Response(200, json={'model': 'offline', 'usage': {
            'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15},
            'choices': [{'message': {'content': json.dumps({
                'items': [], 'revisit_ids': [], 'routing_complete': True})}}]})
    client = OpenAIChatClient('offline-placeholder', model='offline', temperature=0,
        request_parameters=parameters(), transport=httpx.MockTransport(provider))
    sink = Sink()
    models = RecordedSessionModels(cfg, {'base': client}, None, sink, 'offline', uuid4())
    try:
        result = await models.ask('base', operation, {'memory': []}, Extraction, stage='P1')
        assert result.routing_complete
        assert len(requests) == 1
        assert [r.outcome for r in sink.rows] == ['started', 'success']
        assert sink.rows[-1].usage.total_tokens == 15
    finally:
        await client.close()
