"""Session 3 release gates for the Ecore provider."""
import asyncio
import json
from pathlib import Path

import pytest
from fastmcp import Client

from emf_graphrag.__main__ import create_app
from emf_graphrag.core import Snapshot, config_from_file
from scripts.export_capabilities import EXPECTED, export, validate_records


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'fixture.toml'


def snapshot():
    return Snapshot(config_from_file(str(FIXTURE)))


def test_ecore_01_native_tool_contract():
    baseline = json.loads((ROOT / 'tests/fixtures/ecore-tools-baseline.json').read_text())

    async def check():
        async with Client(create_app(config_from_file(str(FIXTURE)))) as client:
            observed = []
            for tool in await client.list_tools():
                observed.append({
                    'name': tool.name,
                    'title': tool.title,
                    'description': tool.description,
                    'annotations': tool.annotations.model_dump(by_alias=False, exclude_none=True, exclude_defaults=True),
                    'input_schema': tool.input_schema,
                    'output_schema': tool.output_schema,
                    'meta': tool.meta,
                })
            assert observed == baseline
            assert {tool['name'] for tool in observed} == set(EXPECTED)
            assert all(not tool['name'].startswith('ecore_') for tool in observed)

    asyncio.run(check())


def test_ecore_02_search_fetch_stable_ids_and_unknowns():
    first, second = snapshot(), snapshot()
    for query in ('PaymentInitiation', 'BusinessTransaction'):
        hits = first.search(query)['results']
        assert hits == second.search(query)['results']
        for hit in hits:
            fetched = first.fetch(hit['id'])
            assert fetched['id'] == hit['id']
            assert fetched['url'] == hit['url']
            assert fetched == second.fetch(hit['id'])
    missing = first.fetch('unknown-id')
    assert missing['found'] is False and missing['url'] is None
    assert first.fetch('DUP')['found'] is False
    assert first.neighborhood('unknown-id')['found'] is False


def test_ecore_03_type_and_filter_boundaries():
    s = snapshot()
    full = 'urn:test:iso20022#BusinessTransaction'
    assert s.describe_type('BusinessTransaction') == s.describe_type(full)
    assert s.describe_type('BusinessActivity')['found'] is False
    assert s.search_elements('Transfer', type_id='BusinessTransaction') == s.search_elements('Transfer', type_id=full)
    assert len(s.search_elements('Transfer', limit=1)['results']) == 1
    with pytest.raises(ValueError, match='limit must be 1..100'):
        s.search_elements('Transfer', limit=0)
    with pytest.raises(ValueError, match='Unknown Ecore type'):
        s.search_elements('Transfer', type_id='BusinessActivity')


def test_ecore_04_cycle_and_depth():
    s = snapshot()
    process = s.search_elements('PaymentInitiation')['results'][0]['id']
    zero = s.neighborhood(process, depth=0)
    assert [node['id'] for node in zero['nodes']] == [process]
    assert zero['edges'] == []
    two = s.neighborhood(process, depth=2)
    assert len({node['id'] for node in two['nodes']}) == len(two['nodes'])
    assert any(edge['target'] == process for edge in two['edges'])
    assert len(s.neighborhood(process, depth=5)['nodes']) == 5
    assert s.neighborhood(process, depth=5) == snapshot().neighborhood(process, depth=5)
    assert s.neighborhood(process, depth=6)['found'] is False
    assert s.neighborhood(s._node_to_item[process], depth=2) == two


def test_ecore_05_resource_and_progress():
    messages = []
    s = Snapshot(config_from_file(str(FIXTURE)), progress=messages.append)
    assert s.schema()['source_revision'] == 'synthetic-iso-v1'
    assert 'urn:test:iso20022#BusinessProcess' in {item['id'] for item in s.schema()['types']}
    assert messages[0].startswith('Loading Ecore metamodel')
    assert messages[-1].startswith('Model graph ready:')

    async def check():
        async with Client(create_app(config_from_file(str(FIXTURE)))) as client:
            resources = await client.list_resources()
            assert [str(item.uri) for item in resources] == ['ecore://schema']
            content = await client.read_resource('ecore://schema')
            assert 'synthetic-iso-v1' in str(content)

    asyncio.run(check())


def test_capability_validation_and_export(tmp_path):
    records = json.loads((ROOT / 'capabilities/capabilities.json').read_text())
    schema = json.loads((ROOT / 'capabilities/capability.schema.json').read_text())
    validate_records(records, schema)
    assert {item['native']: item['id'] for item in records} == EXPECTED
    with pytest.raises(ValueError, match='duplicate'):
        validate_records(records + [records[0]], schema)
    with pytest.raises(ValueError, match='capability 0'):
        validate_records([dict(records[0], exposure='secret')] + records[1:], schema)
    manifest = export(tmp_path)
    assert manifest['capability_count'] == 5
    assert manifest['contract_version'] == '2.0.0'
    assert (tmp_path / 'SHA256SUMS').is_file()
