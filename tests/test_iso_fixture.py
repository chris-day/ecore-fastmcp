import asyncio
import json
import re
import signal
import socket
import subprocess
import time
from pathlib import Path

import httpx
import pytest
from fastmcp import Client
from emf_graphrag.core import Snapshot, config_from_file
from emf_graphrag.__main__ import create_app

ROOT = Path(__file__).resolve().parents[1]


def test_iso_fixture_graph():
    s = Snapshot(config_from_file(str(ROOT / 'fixture.toml')))
    assert len(s.nodes) == 5
    assert len(s.unresolved) == 1
    assert s.unresolved[0]['target_uri'] == 'absent.custom#/'
    process = s.search_elements('PaymentInitiation')['results'][0]['id']
    result = s.neighborhood(process, depth=1)
    traces = [e for e in result['edges'] if e['reference'] == 'businessProcessTrace']
    assert len(traces) == 2
    assert [e['index'] for e in traces] == [0, 1]
    tx = next(e['target'] for e in result['edges'] if e['reference'] == 'businessProcessTrace')
    assert s.nodes[tx]['source_uri'].endswith('iso-transactions.custom')
    assert any(e['reference'] == 'process' and e['target'] == process for e in s.neighborhood(tx)['edges'])
    assert s.neighborhood(process, limit=1)['truncated']
    evidence_id = s._node_to_item[process]
    assert s.neighborhood(evidence_id)['nodes'] == s.neighborhood(process)['nodes']
    assert s.neighborhood(evidence_id)['edges'] == s.neighborhood(process)['edges']
    message_id = next(n['id'] for n in s.nodes.values() if n['explicit_id'] == 'MESSAGE-DEF')
    assert s.neighborhood('MESSAGE-DEF')['nodes'] == s.neighborhood(message_id)['nodes']
    assert s.fetch(message_id)['id'] == s.fetch(s._node_to_item[message_id])['id']
    assert s.fetch('MESSAGE-DEF')['id'] == s.fetch(message_id)['id']
    assert s.fetch('not-in-loaded-resource')['found'] is False
    assert s.fetch('not-in-loaded-resource')['url'] is None
    assert s.neighborhood(process, depth=6)['found'] is False
    assert s.neighborhood(process, limit=501)['found'] is False
    assert s.neighborhood(process, direction='sideways')['found'] is False
    absent = s.neighborhood('not-in-loaded-resource')
    assert absent['found'] is False
    assert absent['nodes'] == []
    assert 'model.resources' in absent['message']
    dup = [n for n in s.nodes.values() if n['explicit_id'] == 'DUP']
    assert len(dup) == 2 and dup[0]['id'] != dup[1]['id']
    ambiguous = s.neighborhood('DUP')
    assert ambiguous['found'] is False
    assert ambiguous['matches'] == sorted(n['id'] for n in dup)
    assert s.fetch('DUP')['matches'] == ambiguous['matches']
    assert s.types['urn:test:iso20022#BusinessTransaction']['supertypes'] == ['urn:test:iso20022#RepositoryItem']


def test_type_names_and_errors():
    s = Snapshot(config_from_file(str(ROOT / 'fixture.toml')))
    expected = 'urn:test:iso20022#BusinessTransaction'
    assert s.describe_type('BusinessTransaction')['id'] == expected
    assert s.describe_type(' urn:test:iso20022#//BusinessTransaction ')['id'] == expected
    assert s.search_elements('Transfer', type_id='BusinessTransaction')['results'][0]['type_id'] == expected
    missing = s.describe_type('BusinessTransacton')
    assert missing['found'] is False
    assert missing['suggestions'][0] == {'id': expected, 'name': 'BusinessTransaction'}
    assert missing['schema_resource'] == 'ecore://schema'
    assert s.describe_type('BusinessActivity')['found'] is False
    with pytest.raises(ValueError, match='Unknown Ecore type'):
        s.search_elements('transaction', type_id='MissingType')
    app = create_app(config_from_file(str(ROOT / 'fixture.toml')))
    assert 'Read ecore://schema' in app.instructions


def test_http_client(tmp_path):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    config = tmp_path / 'fixture.toml'
    fixture = ROOT / 'tests' / 'fixtures'
    config.write_text(f'''[model]\nmetamodels = ["{fixture / 'iso-fixture.ecore'}"]\nresources = ["{fixture / 'iso-process.xmi'}", "{fixture / 'iso-transactions.custom'}"]\nallowed_roots = ["{fixture}"]\nsource_revision = "synthetic-iso-v1"\n[server]\nservice_name = "mdr-fastmcp"\nhost = "127.0.0.1"\nport = {port}\ncitation_base_url = "https://example.test"\n[retrieval]\nmode = "keyword"\n''')
    proc = subprocess.Popen(['ksh', str(ROOT / 'scripts/run-server.ksh'), '--config', str(config)], cwd=tmp_path,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        endpoint = f'http://127.0.0.1:{port}/mcp'
        for _ in range(60):
            if proc.poll() is not None:
                pytest.fail(f'server exited: {proc.stderr.read().decode()}')
            try:
                response = httpx.get(endpoint, timeout=0.2)
                if response.status_code in (400, 405, 406):
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        else:
            pytest.fail('server did not start')

        async def check():
            async with Client(endpoint) as client:
                assert 'Read ecore://schema' in client.instructions
                tools = {t.name: t for t in await client.list_tools()}
                assert set(tools) == {'search', 'fetch', 'describe_type', 'search_elements', 'get_neighborhood'}
                assert all(t.annotations.read_only_hint for t in tools.values())
                assert list(tools['search'].input_schema['properties']) == ['query']
                assert list(tools['fetch'].input_schema['properties']) == ['id']
                assert set(tools['search'].output_schema['properties']) == {'results'}
                assert {'id', 'title', 'text', 'url'} <= set(tools['fetch'].output_schema['required'])
                assert 'urn:test:iso20022#BusinessProcess' in str(await client.read_resource('ecore://schema'))
                found = await client.call_tool('search', {'query': 'PaymentInitiation'})
                payload = found.structured_content
                assert json.loads(found.content[0].text) == payload
                item = payload['results'][0]
                fetched = await client.call_tool('fetch', {'id': item['id']})
                assert json.loads(fetched.content[0].text) == fetched.structured_content
                assert fetched.structured_content['url'] == item['url']
                empty = await client.call_tool('search', {'query': 'never-exists-xyz'})
                assert empty.structured_content == {'results': []}
                missing_fetch = await client.call_tool('fetch', {'id': 'bad-id'})
                assert not missing_fetch.is_error
                assert missing_fetch.structured_content['found'] is False
                assert 'businessProcessTrace' in fetched.structured_content['text']
                evidence = httpx.get(f'http://127.0.0.1:{port}/evidence/{item["id"]}')
                assert evidence.status_code == 200
                assert 'PaymentInitiation' in evidence.text
                graph = await client.call_tool('search_elements', {'query': 'PaymentInitiation'})
                node_id = graph.structured_content['results'][0]['id']
                by_graph_id = await client.call_tool('fetch', {'id': node_id})
                assert not by_graph_id.is_error
                assert by_graph_id.structured_content['id'] == item['id']
                neighborhood = await client.call_tool('get_neighborhood', {'element_id': node_id})
                assert len([e for e in neighborhood.structured_content['edges'] if e['reference'] == 'businessProcessTrace']) == 2
                invalid_depth = await client.call_tool('get_neighborhood', {'element_id': node_id, 'depth': 6})
                assert not invalid_depth.is_error
                assert invalid_depth.structured_content['found'] is False
                assert '0..5' in invalid_depth.structured_content['message']
                invalid_limit = await client.call_tool('get_neighborhood', {'element_id': node_id, 'limit': 501})
                assert not invalid_limit.is_error
                assert invalid_limit.structured_content['found'] is False
                absent_node = await client.call_tool('get_neighborhood', {'element_id': 'not-in-loaded-resource'})
                assert not absent_node.is_error
                assert absent_node.structured_content['found'] is False
                described = await client.call_tool('describe_type', {'type_id': 'urn:test:iso20022#BusinessProcess'})
                assert described.structured_content['name'] == 'BusinessProcess'
                short_name = await client.call_tool('describe_type', {'type_id': 'BusinessTransaction'})
                assert short_name.structured_content['id'] == 'urn:test:iso20022#BusinessTransaction'
                absent = await client.call_tool('describe_type', {'type_id': 'BusinessActivity'})
                assert not absent.is_error
                assert absent.structured_content['found'] is False
                assert absent.structured_content['schema_resource'] == 'ecore://schema'
                filtered = await client.call_tool('search_elements', {'query': 'Transfer', 'type_id': 'BusinessTransaction'})
                assert all(row['type_id'] == 'urn:test:iso20022#BusinessTransaction'
                           for row in filtered.structured_content['results'])
        asyncio.run(check())
        proc.send_signal(signal.SIGINT)
        stdout, stderr = (output.decode() for output in proc.communicate(timeout=10))
        assert proc.returncode in (0, 130)
        assert re.search(rf'^mdr-fastmcp:INFO:     Started server process \[{proc.pid}\]$',
                         stderr, re.MULTILINE)
        assert re.search(r'^mdr-fastmcp:INFO:     127\.0\.0\.1:\d+ - "POST /mcp HTTP/1\.1" 200 OK$',
                         stdout, re.MULTILINE)
        assert 'KeyboardInterrupt' not in stderr
        assert 'Interrupted; MCP server stopped.' in stderr or 'Finished server process' in stderr
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill(); proc.wait()
