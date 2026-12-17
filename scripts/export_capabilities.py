#!/usr/bin/env python3
"""Validate and export the reviewed Ecore capability bundle for the gateway."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'describe_type': 'urn:uuid:ca241bee-92a3-4444-8194-61e92a317dfa',
    'fetch': 'urn:uuid:c8cd8c6b-88c2-49bf-b909-9c2ddd4cf473',
    'get_neighborhood': 'urn:uuid:91899cbe-d35f-4f01-86cd-a7fcf97b1e83',
    'search': 'urn:uuid:4e93619d-d9f9-462a-ab49-38ecbd53b7ba',
    'search_elements': 'urn:uuid:0cec6393-9c59-4316-b2cb-0e612a6f510f',
}


def validate_records(records: list[dict], schema: dict) -> None:
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for index, record in enumerate(records):
        errors = list(validator.iter_errors(record))
        if errors:
            raise ValueError(f'capability {index}: {errors[0].message}')
    names = [record['native'] for record in records]
    ids = [record['id'] for record in records]
    if len(names) != len(set(names)) or len(ids) != len(set(ids)):
        raise ValueError('duplicate native name or capability ID')
    if {record['native']: record['id'] for record in records} != EXPECTED:
        raise ValueError('Ecore native names or approved capability UUIDs changed')
    if any(record['owner'] != 'ecore' or record['authority'] != 'repository'
           or record['exposure'] != 'public' for record in records):
        raise ValueError('Ecore owner, authority, or exposure changed')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def export(output_dir: Path) -> dict:
    source = ROOT / 'capabilities'
    capability_bytes = (source / 'capabilities.json').read_bytes()
    schema_bytes = (source / 'capability.schema.json').read_bytes()
    records = json.loads(capability_bytes)
    validate_records(records, json.loads(schema_bytes))

    from importlib.metadata import version
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT))
    manifest = {
        'contract_version': '2.0.0',
        'owner': 'ecore',
        'package_version': version('emf-graphrag'),
        'git_revision': revision,
        'worktree_dirty': dirty,
        'capability_count': len(records),
        'capabilities_sha256': digest(capability_bytes),
        'schema_sha256': digest(schema_bytes),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'capabilities.json').write_bytes(capability_bytes)
    manifest_bytes = (json.dumps(manifest, indent=2) + '\n').encode()
    (output_dir / 'release-manifest.json').write_bytes(manifest_bytes)
    (output_dir / 'SHA256SUMS').write_text(
        f'{digest(capability_bytes)}  capabilities.json\n'
        f'{digest(manifest_bytes)}  release-manifest.json\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.output_dir), indent=2))
