from pathlib import Path
import logging
import sys
import time

import pytest
from emf_graphrag.core import Snapshot, config_from_file
from emf_graphrag import __main__ as entry
from uvicorn.config import LOGGING_CONFIG
from uvicorn.logging import DefaultFormatter

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    return Snapshot(config_from_file(str(ROOT / 'payment.toml')))


def test_payment_snapshot():
    s = snapshot()
    assert len(s.nodes) == 3
    pay = next(n for n in s.nodes if n.endswith('#PAY001'))
    debtor = next(n for n in s.nodes if n.endswith('#%2F'))
    result = s.neighborhood(pay, depth=2)
    assert debtor in {n['id'] for n in result['nodes']}
    assert any(e['reference'] == 'debtor' and e['source'] == pay and e['target'] == debtor for e in result['edges'])
    assert len(s.neighborhood(debtor, direction='in')['edges']) == 2
    assert s.search_elements('PAY001')['results'][0]['id'] == pay
    assert s.neighborhood(pay, limit=1)['truncated']
    item = s.search('PAY001')['results'][0]
    fetched = s.fetch(item['id'])
    assert item['url'] == fetched['url']
    assert 'payment-v1' in fetched['text']
    assert s.search('absent-nonsense')['results'] == []


def test_uvicorn_logging_prefix_preserves_default_configuration():
    config = entry._uvicorn_logging_config('mdr-fastmcp')
    assert config['formatters']['default']['fmt'] == 'mdr-fastmcp:%(levelprefix)s %(message)s'
    assert config['formatters']['access']['fmt'].startswith('mdr-fastmcp:%(levelprefix)s ')
    assert config['loggers']['uvicorn.error']['level'] == 'INFO'
    assert LOGGING_CONFIG['formatters']['default']['fmt'] == '%(levelprefix)s %(message)s'
    error = logging.LogRecord('uvicorn.error', logging.ERROR, __file__, 1, 'sample failure', (), None)
    formatter = DefaultFormatter(fmt=config['formatters']['default']['fmt'], use_colors=False)
    assert formatter.format(error) == 'mdr-fastmcp:ERROR:    sample failure'


def test_startup_heartbeat_can_be_disabled_or_configured(capsys):
    with entry.StartupProgress(heartbeat_seconds=None) as progress:
        progress.report('Loading model')
        assert progress.thread is None
    assert 'Still working' not in capsys.readouterr().err

    output = ''
    with entry.StartupProgress(heartbeat_seconds=0.01) as progress:
        progress.report('Loading model')
        deadline = time.monotonic() + 1
        while 'Still working: Loading model' not in output and time.monotonic() < deadline:
            time.sleep(0.01)
            output += capsys.readouterr().err
    assert 'Still working: Loading model' in output


@pytest.mark.parametrize('phase', ['loading', 'serving'])
def test_control_c_exits_without_traceback(monkeypatch, capsys, phase):
    monkeypatch.setattr(sys, 'argv', ['emf_graphrag', '--config', str(ROOT / 'fixture.toml')])
    if phase == 'loading':
        def interrupted_load(*args, **kwargs):
            raise KeyboardInterrupt
        monkeypatch.setattr(entry, 'create_app', interrupted_load)
    else:
        class InterruptedServer:
            def run(self, **kwargs):
                raise KeyboardInterrupt
        monkeypatch.setattr(entry, 'create_app', lambda *args, **kwargs: InterruptedServer())
    assert entry.main() == 130
    output = capsys.readouterr().err
    assert 'Interrupted; MCP server stopped.' in output
    assert 'Traceback' not in output
