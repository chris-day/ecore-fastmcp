"""Opt-in full repository HTTP smoke test (RUN_ISO_FULL=1)."""
import asyncio
import os
import socket
import subprocess
import time
from pathlib import Path

import httpx
import pytest
from fastmcp import Client

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.getenv('RUN_ISO_FULL') != '1', reason='set RUN_ISO_FULL=1 after downloading the official ISO repository')
def test_iso_http_business_to_message_component(tmp_path):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    models = ROOT / 'models'
    config = tmp_path / 'iso.toml'
    config.write_text(f'''[model]
metamodels = ["{models / 'ISO20022.ecore'}"]
resources = ["{models / '20260904_ISO20022_2013_eRepository.iso20022'}"]
allowed_roots = ["{models}"]
source_revision = "iso20022-2013-20260904"
[server]
host = "127.0.0.1"
port = {port}
citation_base_url = "https://starlord.perdl.com"
[retrieval]
mode = "keyword"
''')
    proc = subprocess.Popen(['ksh', str(ROOT / 'scripts/run-server.ksh'), '--config', str(config)],
                            cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        endpoint = f'http://127.0.0.1:{port}/mcp'
        for _ in range(240):
            if proc.poll() is not None:
                pytest.fail(f'ISO server exited: {proc.stderr.read().decode()[-2000:]}')
            try:
                if httpx.get(endpoint, timeout=0.3).status_code in (400, 405, 406):
                    break
            except httpx.TransportError:
                pass
            time.sleep(1)
        else:
            pytest.fail('ISO server did not start within four minutes')

        async def check():
            async with Client(endpoint) as client:
                schema = await client.read_resource('ecore://schema')
                assert 'BusinessComponent' in str(schema)
                found = await client.call_tool('search_elements', {'query': 'PaymentInitiation',
                    'type_id': 'urn:iso:std:iso:20022:2013:ecore#BusinessComponent', 'limit': 1})
                process = found.structured_content['results'][0]
                assert process['id'].endswith('#_FDFRYcTGEeChad0JzLk7QA_-114337072')
                links = await client.call_tool('get_neighborhood', {'element_id': process['id'],
                    'direction': 'out', 'reference_types': ['derivationComponent']})
                edges = links.structured_content['edges']
                assert any(e['target'].endswith('#_PlqLadp-Ed-ak6NoX_4Aeg_326945797') for e in edges)
                hits = await client.call_tool('search', {'query': 'PaymentInitiation'})
                item = next(i for i in hits.structured_content['results'] if i['title'].startswith('PaymentInitiation'))
                record = await client.call_tool('fetch', {'id': item['id']})
                assert 'derivationComponent' in record.structured_content['text']
                assert record.structured_content['url'] == item['url']
        asyncio.run(check())
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
