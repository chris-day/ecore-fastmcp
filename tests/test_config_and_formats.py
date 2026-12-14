from pathlib import Path
import shutil
import pytest
from emf_graphrag.core import Snapshot, config_from_file

ROOT = Path(__file__).resolve().parents[1]


def test_distinct_configurations_and_schema_items():
    iso = Snapshot(config_from_file(str(ROOT / 'fixture.toml')))
    payment = Snapshot(config_from_file(str(ROOT / 'payment.toml')))
    assert 'urn:test:iso20022#BusinessProcess' in iso.types
    assert 'urn:test:iso20022#BusinessProcess' not in payment.types
    assert iso.revision != payment.revision
    item = iso.search('BusinessProcess')['results'][0]
    assert 'Ecore type' in iso.fetch(item['id'])['title']
    assert iso.schema()['coverage']['objects'] == 5
    assert config_from_file(str(ROOT / 'fixture.toml'))['server']['service_name'] == 'ecore-fastmcp'
    assert config_from_file(str(ROOT / 'fixture.toml'))['server']['startup_heartbeat_seconds'] == 30


@pytest.mark.parametrize(('value', 'expected'), [('never', None), (0.02, 0.02), (45, 45)])
def test_startup_heartbeat_configuration(tmp_path, value, expected):
    config = tmp_path / 'config.toml'
    fixture = ROOT / 'tests' / 'fixtures'
    encoded = f'"{value}"' if isinstance(value, str) else str(value)
    config.write_text(f'''[model]
metamodels = ["{fixture / 'iso-fixture.ecore'}"]
resources = ["{fixture / 'iso-process.xmi'}"]
allowed_roots = ["{fixture}"]
[server]
startup_heartbeat_seconds = {encoded}
citation_base_url = "https://example.test"
''')
    assert config_from_file(str(config))['server']['startup_heartbeat_seconds'] == expected


@pytest.mark.parametrize('value', ['0', '-1', 'true', '"Never"', '"off"'])
def test_startup_heartbeat_rejects_invalid_values(tmp_path, value):
    config = tmp_path / 'config.toml'
    fixture = ROOT / 'tests' / 'fixtures'
    config.write_text(f'''[model]
metamodels = ["{fixture / 'iso-fixture.ecore'}"]
resources = ["{fixture / 'iso-process.xmi'}"]
allowed_roots = ["{fixture}"]
[server]
startup_heartbeat_seconds = {value}
citation_base_url = "https://example.test"
''')
    with pytest.raises(ValueError, match='server.startup_heartbeat_seconds'):
        config_from_file(str(config))


@pytest.mark.parametrize('name', ['', '9starts-with-digit', 'has space', 'bad:colon',
                                  'line\nbreak', 'x' * 65, 42, True])
def test_service_name_rejects_invalid_values(tmp_path, name):
    import json
    config = tmp_path / 'config.toml'
    fixture = ROOT / 'tests' / 'fixtures'
    toml_value = json.dumps(name) if not isinstance(name, bool) else str(name).lower()
    config.write_text(f'''[model]
metamodels = ["{fixture / 'iso-fixture.ecore'}"]
resources = ["{fixture / 'iso-process.xmi'}"]
allowed_roots = ["{fixture}"]
[server]
service_name = {toml_value}
citation_base_url = "https://example.test"
''')
    with pytest.raises(ValueError, match='server.service_name'):
        config_from_file(str(config))


def test_config_relative_paths_spaces_and_missing_file(tmp_path, monkeypatch):
    folder = tmp_path / 'model files'
    folder.mkdir()
    for name in ('iso-fixture.ecore', 'iso-process.xmi', 'iso-transactions.custom'):
        shutil.copy(ROOT / 'tests' / 'fixtures' / name, folder / name)
    config = tmp_path / 'config.toml'
    config.write_text('''[model]
metamodels = ["model files/iso-fixture.ecore"]
resources = ["model files/iso-process.xmi"]
allowed_roots = ["model files"]
source_revision = "space-v1"
[server]
citation_base_url = "https://example.test"
''')
    monkeypatch.chdir(ROOT)
    s = Snapshot(config_from_file(str(config)))
    assert len(s.nodes) == 5  # cross-file target loaded from resource closure
    assert any('model files' in node['source_uri'] for node in s.nodes.values())
    config.write_text(config.read_text().replace('iso-process.xmi', 'absent.xmi'))
    with pytest.raises(FileNotFoundError):
        config_from_file(str(config))


@pytest.mark.parametrize('suffix', ['.xmi', '.xml.iso20022', '.arbitrary', ''])
def test_xml_reader_independent_of_suffix(tmp_path, suffix):
    folder = tmp_path / 'models'
    folder.mkdir()
    original = ROOT / 'tests' / 'fixtures'
    shutil.copy(original / 'iso-fixture.ecore', folder / 'iso-fixture.ecore')
    process_name = 'process' + suffix
    target_name = 'target' + suffix
    process = (original / 'iso-process.xmi').read_text().replace('iso-transactions.custom', target_name)
    target = (original / 'iso-transactions.custom').read_text().replace('iso-process.xmi', process_name)
    (folder / process_name).write_text(process)
    (folder / target_name).write_text(target)
    config = tmp_path / 'config.toml'
    config.write_text(f'''[model]
metamodels = ["models/iso-fixture.ecore"]
resources = ["models/{process_name}"]
allowed_roots = ["models"]
source_revision = "suffix-v1"
[server]
citation_base_url = "https://example.test"
''')
    s = Snapshot(config_from_file(str(config)))
    assert len(s.nodes) == 5
    assert any(e['reference'] == 'businessProcessTrace' for e in s.edges)
    assert any(node['source_uri'].endswith(target_name) for node in s.nodes.values())


def test_hybrid_rank_with_deterministic_provider():
    s = Snapshot(config_from_file(str(ROOT / 'fixture.toml')))
    class Embedder:
        def encode(self, text):
            return [1, 0] if 'PaymentInitiation' in text else [0, 1]
    s._embedder = Embedder()
    s._embeddings = {key: s._embedder.encode(s._text(node)) for key, node in s.nodes.items()}
    results = s.search_elements('PaymentInitiation')['results']
    assert results[0]['title'] == 'PaymentInitiation'
    assert results[0]['score'] == 1000


def test_semantic_mode_with_local_test_model(monkeypatch):
    import sys
    import types
    class LocalModel:
        def __init__(self, name, local_files_only=False):
            assert name == 'test-local' and local_files_only
        def encode(self, text):
            return [1.0, 0.0] if 'PaymentInitiation' in text else [0.0, 1.0]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', types.SimpleNamespace(SentenceTransformer=LocalModel))
    cfg = config_from_file(str(ROOT / 'fixture.toml'))
    cfg['retrieval'] = {'mode': 'semantic', 'embedding_model': 'test-local'}
    s = Snapshot(cfg)
    matches = s.search_elements('PaymentInitiation')['results']
    assert matches[0]['title'] == 'PaymentInitiation'
    assert matches[0]['score'] == 1000


def test_semantic_mode_reports_missing_model():
    cfg = config_from_file(str(ROOT / 'fixture.toml'))
    cfg['retrieval'] = {'mode': 'semantic'}
    with pytest.raises(ValueError, match='embedding_model'):
        Snapshot(cfg)


def test_logical_uri_mapping(tmp_path):
    folder = tmp_path / 'models'
    folder.mkdir()
    original = ROOT / 'tests' / 'fixtures'
    for name in ('iso-fixture.ecore', 'iso-process.xmi', 'iso-transactions.custom'):
        shutil.copy(original / name, folder / name)
    path = folder / 'iso-process.xmi'
    path.write_text(path.read_text().replace('iso-transactions.custom', 'logical:/transactions'))
    config = tmp_path / 'config.toml'
    config.write_text('''[model]
metamodels = ["models/iso-fixture.ecore"]
resources = ["models/iso-process.xmi"]
allowed_roots = ["models"]
source_revision = "mapped-v1"
[model.uri_mappings]
"logical:/transactions" = "iso-transactions.custom"
[server]
citation_base_url = "https://example.test"
''')
    s = Snapshot(config_from_file(str(config)))
    assert len(s.nodes) == 5
    assert len([e for e in s.edges if e['reference'] == 'businessProcessTrace']) == 2
