"""Streamable HTTP MCP entry point."""
import argparse
import json
from starlette.responses import HTMLResponse, PlainTextResponse
from fastmcp import FastMCP
from .core import Snapshot, config_from_file


def create_app(config):
    snapshot = Snapshot(config)
    mcp = FastMCP('EMF GraphRAG', instructions=(
        'This server exposes a read-only snapshot of Ecore types and EMF model objects. '
        'Read ecore://schema to discover actual type IDs and model coverage before querying. '
        'Do not infer Ecore classes or references from conceptual terms or diagrams. '
        'Use describe_type to inspect a class; a found=false result means that class is absent '
        'from the loaded metamodel. Use search_elements for instances and get_neighborhood '
        'for resolved typed links. Cite records returned by search and fetch.'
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
            'url': {'type': 'string', 'format': 'uri'}, 'metadata': {'type': 'object'}}})
    def fetch(id: str) -> dict:
        """Retrieve the complete evidence record for a search result ID."""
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
        """Traverse directed typed references from a model object."""
        return snapshot.neighborhood(element_id, direction, reference_types, depth, limit)

    @mcp.custom_route('/evidence/{item_id}', methods=['GET'])
    async def evidence(request):
        try:
            record = snapshot.fetch(request.path_params['item_id'])
        except ValueError:
            return PlainTextResponse('Unknown evidence ID', status_code=404)
        body = '<!doctype html><html><head><meta charset="utf-8"><title>' + _escape(record['title']) + '</title></head><body><main><h1>' + _escape(record['title']) + '</h1><pre>' + _escape(record['text']) + '</pre></main></body></html>'
        return HTMLResponse(body)
    return mcp


def _escape(value):
    import html
    return html.escape(value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = config_from_file(args.config)
    app = create_app(config)
    tls = config['server'].get('tls')
    uvicorn_config = {'ssl_certfile': str(tls['certfile']), 'ssl_keyfile': str(tls['keyfile'])} if tls else None
    app.run(transport='http', host=config['server']['host'], port=config['server']['port'],
            path='/mcp', show_banner=False, uvicorn_config=uvicorn_config)


if __name__ == '__main__':
    main()
