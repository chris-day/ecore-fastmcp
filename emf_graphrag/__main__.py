"""Streamable HTTP MCP entry point."""
import argparse
from copy import deepcopy
import json
import sys
import threading
import time
from starlette.responses import HTMLResponse, PlainTextResponse
from fastmcp import FastMCP
from uvicorn.config import LOGGING_CONFIG
from . import service
from .core import Snapshot, config_from_file


class StartupProgress:
    def __init__(self, heartbeat_seconds=30):
        self.started = time.monotonic()
        self.heartbeat_seconds = heartbeat_seconds
        self.phase = 'starting'
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.thread = None

    def __enter__(self):
        if self.heartbeat_seconds is not None:
            self.start_heartbeat(self.heartbeat_seconds)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.stopped.set()
        if self.thread is not None:
            self.thread.join()

    def start_heartbeat(self, seconds):
        self.heartbeat_seconds = seconds
        self.thread = threading.Thread(target=self._heartbeat, daemon=True)
        self.thread.start()

    def report(self, message):
        with self.lock:
            self.phase = message
            service.notify(message)
            print(f'[startup +{time.monotonic() - self.started:.0f}s] {message}',
                  file=sys.stderr, flush=True)

    def _heartbeat(self):
        while not self.stopped.wait(self.heartbeat_seconds):
            with self.lock:
                print(f'[startup +{time.monotonic() - self.started:.0f}s] Still working: {self.phase}',
                      file=sys.stderr, flush=True)


def create_app(config, progress=None):
    return _build_mcp(Snapshot(config, progress=progress))


def _build_mcp(snapshot):
    mcp = FastMCP('EMF GraphRAG', instructions=(
        'This server exposes a read-only snapshot of Ecore types and EMF model objects. '
        'Read ecore://schema to discover actual type IDs and model coverage before querying. '
        'Do not infer Ecore classes or references from conceptual terms or diagrams. '
        'Use describe_type to inspect a class; a found=false result means that class is absent '
        'from the loaded metamodel. Use search_elements for instances and get_neighborhood '
        'for resolved typed links. get_neighborhood accepts a graph ID, evidence ID, or unique '
        'XMI ID from the loaded snapshot; depth must be 0..5 and limit 1..500. '
        'fetch also accepts graph and unique XMI IDs. A found=false result means the request '
        'could not be resolved; do not cite it. Cite resolved records returned by search and fetch.'
    ))
    read_only = {'readOnlyHint': True}

    @mcp.resource('ecore://schema')
    def schema() -> str:
        return json.dumps(snapshot.schema(), ensure_ascii=False, sort_keys=True)

    @mcp.tool(annotations=read_only, output_schema={
        'type': 'object', 'required': ['results'], 'properties': {'results': {'type': 'array',
        'items': {'type': 'object', 'required': ['id', 'title', 'url'], 'properties': {
            'id': {'type': 'string'}, 'title': {'type': 'string'}, 'url': {'type': 'string', 'format': 'uri'}}}}}})
    def search(query: str) -> dict:
        """Find citable model evidence by ID, name, or keyword."""
        return snapshot.search(query)

    @mcp.tool(annotations=read_only, output_schema={
        'type': 'object', 'required': ['id', 'title', 'text', 'url'], 'properties': {
            'id': {'type': 'string'}, 'title': {'type': 'string'}, 'text': {'type': 'string'},
            'url': {'type': ['string', 'null'], 'format': 'uri'}, 'metadata': {'type': 'object'},
            'found': {'type': 'boolean'}}})
    def fetch(id: str) -> dict:
        """Fetch evidence by search ID, graph ID, or unique XMI ID; missing IDs return found=false."""
        return snapshot.fetch(id)

    @mcp.tool(annotations=read_only)
    def describe_type(type_id: str) -> dict:
        """Describe an Ecore class by name or schema ID; absent classes return found=false and suggestions."""
        return snapshot.describe_type(type_id)

    @mcp.tool(annotations=read_only)
    def search_elements(query: str, type_id: str | None = None, limit: int = 20) -> dict:
        """Find model objects by ID, name, or keywords; type_id accepts a class name or schema ID."""
        return snapshot.search_elements(query, type_id, limit)

    @mcp.tool(annotations=read_only)
    def get_neighborhood(element_id: str, direction: str = 'both', reference_types: list[str] | None = None,
                         depth: int = 1, limit: int = 100) -> dict:
        """Traverse links by graph, evidence, or unique XMI ID; invalid requests return found=false."""
        return snapshot.neighborhood(element_id, direction, reference_types, depth, limit)

    @mcp.custom_route('/evidence/{item_id}', methods=['GET'])
    async def evidence(request):
        record = snapshot.fetch(request.path_params['item_id'])
        if record.get('found') is False:
            return PlainTextResponse('Unknown evidence ID', status_code=404)
        body = '<!doctype html><html><head><meta charset="utf-8"><title>' + _escape(record['title']) + '</title></head><body><main><h1>' + _escape(record['title']) + '</h1><pre>' + _escape(record['text']) + '</pre></main></body></html>'
        return HTMLResponse(body)
    return mcp


def _escape(value):
    import html
    return html.escape(value)


def _uvicorn_logging_config(service_name):
    config = deepcopy(LOGGING_CONFIG)
    for formatter in ('default', 'access'):
        config['formatters'][formatter]['fmt'] = (
            f'{service_name}:' + config['formatters'][formatter]['fmt'])
    return config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    try:
        with StartupProgress(heartbeat_seconds=None) as progress:
            progress.report(f'Reading configuration {args.config}')
            config = config_from_file(args.config)
            if config['server']['startup_heartbeat_seconds'] is not None:
                progress.start_heartbeat(config['server']['startup_heartbeat_seconds'])
            if service.enabled():
                snapshot = Snapshot(config, progress=progress.report)
                app = _build_mcp(snapshot)
                summary = f"{snapshot.revision}, {len(snapshot.nodes):,} objects"
            else:
                app = create_app(config, progress=progress.report)
            scheme = 'HTTPS' if config['server'].get('tls') else 'HTTP'
            progress.report(f'Model loaded; starting {scheme} listener on '
                            f'{config["server"]["host"]}:{config["server"]["port"]}/mcp')
        tls = config['server'].get('tls')
        uvicorn_config = {'log_config': _uvicorn_logging_config(config['server']['service_name'])}
        if tls:
            uvicorn_config.update(ssl_certfile=str(tls['certfile']), ssl_keyfile=str(tls['keyfile']))
        if service.enabled():
            service.run(app.http_app(path='/mcp'), host=config['server']['host'],
                        port=config['server']['port'], **uvicorn_config,
                        status=f"Serving MCP, {summary} loaded in {time.monotonic()-progress.started:.1f}s")
            return 0
        app.run(transport='http', host=config['server']['host'], port=config['server']['port'],
                path='/mcp', show_banner=False, uvicorn_config=uvicorn_config)
    except KeyboardInterrupt:
        print('Interrupted; MCP server stopped.', file=sys.stderr, flush=True)
        return 130
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
