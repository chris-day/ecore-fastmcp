"""Direct HTTPS smoke test with certificate verification."""
import asyncio
import socket
import ssl
import subprocess
import time
from pathlib import Path

import httpx
import pytest
from fastmcp import Client

ROOT = Path(__file__).resolve().parents[1]


def test_direct_https(tmp_path, monkeypatch):
    cert = tmp_path / 'localhost.crt'
    key = tmp_path / 'localhost.key'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                    '-keyout', str(key), '-out', str(cert), '-subj', '/CN=localhost',
                    '-addext', 'subjectAltName=DNS:localhost'], check=True, capture_output=True)
    monkeypatch.setenv('SSL_CERT_FILE', str(cert))
    trust = ssl.create_default_context(cafile=str(cert))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    fixture = ROOT / 'tests' / 'fixtures'
    config = tmp_path / 'https.toml'
    config.write_text(f'''[model]
metamodels = ["{fixture / 'iso-fixture.ecore'}"]
resources = ["{fixture / 'iso-process.xmi'}", "{fixture / 'iso-transactions.custom'}"]
allowed_roots = ["{fixture}"]
source_revision = "https-test"
[server]
host = "127.0.0.1"
port = {port}
citation_base_url = "https://localhost:{port}"
[server.tls]
certfile = "localhost.crt"
keyfile = "localhost.key"
''')
    proc = subprocess.Popen(['ksh', str(ROOT / 'scripts/run-server.ksh'), '--config', str(config)],
                            cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        endpoint = f'https://localhost:{port}/mcp'
        for _ in range(60):
            if proc.poll() is not None:
                pytest.fail(proc.stderr.read().decode()[-2000:])
            try:
                if httpx.get(endpoint, verify=trust, timeout=0.2).status_code in (400, 405, 406):
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        else:
            pytest.fail('HTTPS server did not start')
        async def check():
            async with Client(endpoint) as client:
                assert 'search' in {t.name for t in await client.list_tools()}
                result = await client.call_tool('search', {'query': 'PaymentInitiation'})
                item = result.structured_content['results'][0]
                assert item['url'].startswith(f'https://localhost:{port}/evidence/')
                page = httpx.get(item['url'], verify=trust)
                assert page.status_code == 200 and 'PaymentInitiation' in page.text
        asyncio.run(check())
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
