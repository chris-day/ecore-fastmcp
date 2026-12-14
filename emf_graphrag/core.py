"""Configuration, immutable JSON records, and retrieval over PyEcore models."""
from __future__ import annotations

import hashlib
import difflib
import math
import json
import re
import tomllib
from collections import defaultdict, deque
from pathlib import Path
from lxml import etree
from urllib.parse import quote, urlparse

from pyecore.ecore import EPackage, EReference, EAttribute, EEnum, EEnumLiteral, EProxy
from pyecore.resources import ResourceSet, URI
from pyecore.resources.xmi import XMIResource


DEFAULT_SERVICE_NAME = 'ecore-fastmcp'
SERVICE_NAME_PATTERN = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,63}\Z')


def config_from_file(filename: str) -> dict:
    path = Path(filename).resolve(strict=True)
    with path.open('rb') as stream:
        cfg = tomllib.load(stream)
    model = cfg.get('model', {})
    for key in ('metamodels', 'resources', 'allowed_roots'):
        values = model.get(key)
        if not isinstance(values, list) or not values or not all(isinstance(x, str) and x for x in values):
            raise ValueError(f'model.{key} must be a nonempty list of paths')
    roots = [(path.parent / x).resolve(strict=True) for x in model['allowed_roots']]
    def resolve_entry(value):
        entry = (path.parent / value).resolve(strict=True)
        if not entry.is_file() or not any(entry.is_relative_to(root) for root in roots):
            raise ValueError(f'Entry outside allowed roots or not a file: {value}')
        return entry
    model['metamodels'] = [resolve_entry(x) for x in model['metamodels']]
    model['resources'] = [resolve_entry(x) for x in model['resources']]
    model['allowed_roots'] = roots
    model.setdefault('source_revision', 'unspecified')
    server = cfg.setdefault('server', {})
    server.setdefault('host', '127.0.0.1')
    server.setdefault('port', 8000)
    service_name = server.setdefault('service_name', DEFAULT_SERVICE_NAME)
    if not isinstance(service_name, str) or not SERVICE_NAME_PATTERN.fullmatch(service_name):
        raise ValueError('server.service_name must be 1–64 characters: start with a letter, '
                         'then use only letters, digits, dots, underscores, or hyphens')
    heartbeat = server.setdefault('startup_heartbeat_seconds', 30)
    if heartbeat == 'never':
        server['startup_heartbeat_seconds'] = None
    elif (isinstance(heartbeat, bool) or not isinstance(heartbeat, (int, float))
          or not math.isfinite(heartbeat) or heartbeat <= 0):
        raise ValueError('server.startup_heartbeat_seconds must be a positive number '
                         'of seconds or "never"')
    base = server.get('citation_base_url', '')
    if not base or urlparse(base).scheme != 'https' or not urlparse(base).netloc:
        raise ValueError('server.citation_base_url must be an absolute HTTPS URL')
    tls = server.get('tls')
    if tls is not None:
        if not isinstance(tls, dict) or not tls.get('certfile') or not tls.get('keyfile'):
            raise ValueError('server.tls requires certfile and keyfile')
        for field in ('certfile', 'keyfile'):
            candidate = (path.parent / tls[field]).resolve(strict=True)
            if not candidate.is_file():
                raise ValueError(f'server.tls.{field} is not a file: {candidate}')
            tls[field] = candidate
    cfg.setdefault('retrieval', {}).setdefault('mode', 'keyword')
    return cfg


def _packages(root):
    yield root
    for child in root.eSubpackages:
        yield from _packages(child)


def _type_id(cls):
    package = cls.ePackage
    return f'{package.nsURI}#{cls.name}'


def _feature(feature):
    target = feature.eType
    return {'name': feature.name, 'kind': 'reference' if isinstance(feature, EReference) else 'attribute',
            'type': _type_id(target) if getattr(target, 'ePackage', None) else target.name,
            'lower': feature.lowerBound, 'upper': feature.upperBound,
            'ordered': feature.ordered, 'default': feature.defaultValueLiteral,
            'containment': bool(getattr(feature, 'containment', False)),
            'opposite': getattr(getattr(feature, 'eOpposite', None), 'name', None)}


def _safe(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, EEnumLiteral):
        return value.literal if value.literal is not None else value.name
    return str(value)


def _decode_enum_literals(package):
    """Teach loaded Ecore enums to accept their declared XMI literal strings."""
    for classifier in package.eClassifiers:
        if not isinstance(classifier, EEnum):
            continue
        by_literal = {item.literal: item for item in classifier.eLiterals
                      if item.literal is not None}
        original_from_string = classifier.from_string

        def from_string(value, *, literals=by_literal, original=original_from_string):
            return literals[value] if value in literals else original(value)

        classifier.from_string = from_string


class TypeLookupError(ValueError):
    def __init__(self, message, candidates=()):
        super().__init__(message)
        self.candidates = candidates


class ScopedResourceSet(ResourceSet):
    def __init__(self, roots):
        super().__init__()
        self.roots = roots

    def get_resource(self, uri, options=None, **kwargs):
        location = uri.plain if isinstance(uri, URI) else str(uri)
        if '://' in location or not any(Path(location).resolve().is_relative_to(root) for root in self.roots):
            raise ValueError(f'Resource outside allowed roots: {location}')
        return super().get_resource(uri, options=options, **kwargs)


class Snapshot:
    def __init__(self, cfg: dict, progress=None):
        self.cfg = cfg
        self._progress = progress or (lambda message: None)
        self.revision = cfg['model']['source_revision']
        self.rs = ScopedResourceSet(cfg['model']['allowed_roots'])
        self.rs.resource_factory['*'] = XMIResource
        self.types = {}
        self.nodes = {}
        self.edges = []
        self.unresolved = []
        self.forward = defaultdict(list)
        self.reverse = defaultdict(list)
        self._objects = {}
        self._item_to_node = {}
        self._node_to_item = {}
        self._explicit_to_nodes = defaultdict(list)
        self._type_to_item = {}
        self._item_to_type = {}
        self._load()
        self._embeddings = None
        if cfg['retrieval']['mode'] == 'semantic':
            model_name = cfg['retrieval'].get('embedding_model')
            if not model_name:
                raise ValueError('retrieval.embedding_model is required in semantic mode')
            try:
                from sentence_transformers import SentenceTransformer
                self._progress('Loading the local embedding model')
                self._embedder = SentenceTransformer(model_name, local_files_only=True)
                self._embeddings = {}
                for index, (key, node) in enumerate(self.nodes.items(), 1):
                    self._embeddings[key] = self._embedder.encode(self._text(node))
                    if index % 25000 == 0:
                        self._progress(f'Embedded {index:,} model objects')
                self._progress(f'Embedded {len(self._embeddings):,} model objects')
            except Exception as exc:
                raise RuntimeError(f'Embedding initialization failed: {exc}') from exc
        elif cfg['retrieval']['mode'] != 'keyword':
            raise ValueError('retrieval.mode must be keyword or semantic')

    def _load(self):
        model = self.cfg['model']
        for path in model['metamodels']:
            self._progress(f'Loading Ecore metamodel {path.name}')
            res = self.rs.get_resource(URI(str(path)))
            for root in res.contents:
                if isinstance(root, EPackage):
                    for package in _packages(root):
                        self.rs.metamodel_registry[package.nsURI] = package
                        _decode_enum_literals(package)
                        for cls in package.eClassifiers:
                            if hasattr(cls, 'eStructuralFeatures'):
                                self.types[_type_id(cls)] = {
                                    'id': _type_id(cls), 'name': cls.name, 'package': package.nsURI,
                                    'supertypes': [_type_id(s) for s in cls.eSuperTypes],
                                    'declared_features': [_feature(f) for f in cls.eStructuralFeatures],
                                    'features': [_feature(f) for f in cls.eAllStructuralFeatures()]}
        self._progress(f'Loaded {len(self.types):,} Ecore classes')
        roots = model['allowed_roots']
        for logical, local in model.get('uri_mappings', {}).items():
            mapped = (roots[0] / local).resolve()
            if not any(mapped.is_relative_to(root) for root in roots):
                raise ValueError(f'URI mapping outside allowed roots: {logical}')
            self.rs.uri_mapper[logical] = str(mapped)
        pending = list(model['resources'])
        loaded = set()
        while pending:
            path = pending.pop(0)
            if path in loaded:
                continue
            self._progress(f'Parsing EMF resource {path.name}')
            self.rs.get_resource(URI(str(path)))
            loaded.add(path)
            self._progress(f'Scanning cross-file links in {path.name}')
            # XMI hrefs can name resources that are not explicit entry files.
            try:
                for _, element in etree.iterparse(str(path), events=('end',), huge_tree=True):
                    href = element.get('href')
                    if href:
                        target = href.split('#', 1)[0]
                        if target:
                            for logical, local in model.get('uri_mappings', {}).items():
                                if target.startswith(logical):
                                    target = target.replace(logical, str(roots[0] / local), 1)
                                    break
                            candidate = (path.parent / target).resolve()
                            if candidate.is_file() and any(candidate.is_relative_to(root) for root in roots):
                                pending.append(candidate)
                    element.clear()
                    while element.getprevious() is not None:
                        del element.getparent()[0]
            except etree.XMLSyntaxError as exc:
                raise ValueError(f'Invalid XML/XMI resource {path}: {exc}') from exc
        self._progress(f'Loaded {len(loaded):,} EMF resource(s); indexing model objects')
        resources = list(self.rs.resources.values())
        for resource in resources:
            uri = resource.uri.plain
            if uri.endswith('.ecore'):
                continue
            path = Path(uri)
            if not path.exists() or not any(path.resolve().is_relative_to(root) for root in roots):
                self.unresolved.append({'source': None, 'target_uri': uri, 'reason': 'outside allowed roots or missing'})
                continue
            for obj in self._walk(resource):
                fragment = obj.eURIFragment()
                explicit = getattr(obj, '_internal_id', None)
                if not explicit:
                    for attr in obj.eClass.eAllAttributes():
                        if attr.iD and obj.eGet(attr):
                            explicit = str(obj.eGet(attr)); break
                node_id = f'{uri}#{quote(str(explicit or fragment), safe="")}'
                self._objects[id(obj)] = node_id
                attrs = {}
                for feature in obj.eClass.eAllAttributes():
                    try:
                        val = obj.eGet(feature)
                        attrs[feature.name] = {'value': [_safe(x) for x in val] if feature.many else _safe(val),
                                               'is_set': bool(obj.eIsSet(feature))}
                    except Exception:
                        continue
                self.nodes[node_id] = {'id': node_id, 'type_id': _type_id(obj.eClass),
                    'source_uri': uri, 'fragment': str(fragment), 'explicit_id': explicit,
                    'source_revision': self.revision, 'attributes': attrs}
                if explicit:
                    self._explicit_to_nodes[str(explicit)].append(node_id)
                if len(self.nodes) % 25000 == 0:
                    self._progress(f'Indexed {len(self.nodes):,} model objects')
        self._progress(f'Indexed {len(self.nodes):,} model objects; resolving references')
        processed = 0
        for resource in resources:
            if resource.uri.plain.endswith('.ecore'):
                continue
            for obj in self._walk(resource):
                source = self._objects.get(id(obj))
                if source is None:
                    continue
                processed += 1
                if processed % 25000 == 0:
                    self._progress(f'Checked references on {processed:,} objects; found {len(self.edges):,} links')
                for feature in obj.eClass.eAllReferences():
                    try:
                        value = obj.eGet(feature)
                        targets = list(value) if feature.many else [value]
                    except Exception as exc:
                        self.unresolved.append({'source': source, 'reference': feature.name, 'target_uri': str(exc)})
                        continue
                    for index, target in enumerate(targets):
                        if target is None:
                            continue
                        try:
                            actual = target.force_resolve() if isinstance(target, EProxy) else target
                            resolved = self._objects.get(id(actual))
                        except Exception:
                            resolved = None
                        if resolved is None:
                            self.unresolved.append({'source': source, 'reference': feature.name,
                                'target_uri': str(getattr(target, '_proxy_path', '?'))})
                            continue
                        edge = {'source': source, 'target': resolved, 'reference': feature.name,
                                'reference_type': f'{_type_id(obj.eClass)}.{feature.name}', 'index': index,
                                'containment': feature.containment}
                        self.edges.append(edge)
                        self.forward[source].append(edge)
                        self.reverse[resolved].append(edge)
        self._progress(f'Found {len(self.edges):,} links; sorting and building evidence IDs')
        self.edges.sort(key=lambda e: (e['source'], e['reference'], e['index'], e['target']))
        for type_id in self.types:
            item_id = hashlib.sha256(f'{self.revision}\0schema\0{type_id}'.encode()).hexdigest()[:32]
            self._type_to_item[type_id] = item_id
            self._item_to_type[item_id] = type_id
        for node_id in self.nodes:
            item_id = hashlib.sha256(f'{self.revision}\0{node_id}'.encode()).hexdigest()[:32]
            self._node_to_item[node_id] = item_id
            self._item_to_node[item_id] = node_id
        self._progress(f'Model graph ready: {len(self.nodes):,} objects, {len(self.edges):,} links, '
                       f'{len(self.unresolved):,} unresolved references')

    @staticmethod
    def _walk(resource):
        for root in resource.contents:
            yield root
            yield from root.eAllContents()

    def schema(self):
        from collections import Counter
        counts = Counter(node['type_id'] for node in self.nodes.values())
        return {'source_revision': self.revision, 'types': [self.types[k] for k in sorted(self.types)],
                'coverage': {'objects': len(self.nodes), 'edges': len(self.edges),
                             'unresolved': len(self.unresolved), 'objects_by_type': dict(sorted(counts.items()))},
                'unresolved_references': self.unresolved}

    def _resolve_type_id(self, type_id):
        requested = type_id.strip()
        if requested.startswith('Ecore type: '):
            requested = requested.removeprefix('Ecore type: ').strip()
        requested = requested.replace('#//', '#', 1)
        if requested in self.types:
            return requested
        matches = [key for key, typ in self.types.items()
                   if requested.casefold() in (key.casefold(), typ['name'].casefold())]
        if len(matches) == 1:
            return matches[0]
        if matches:
            raise TypeLookupError(f'Ambiguous Ecore type {type_id!r}; use a full schema ID.', sorted(matches))
        names = sorted({typ['name'] for typ in self.types.values()})
        suggestions = difflib.get_close_matches(requested, names, n=5, cutoff=0.5)
        hint = f' Similar names: {", ".join(suggestions)}.' if suggestions else ''
        candidates = [key for name in suggestions for key, typ in self.types.items() if typ['name'] == name]
        raise TypeLookupError(
            f'Unknown Ecore type {type_id!r}. Use a type name or an ID from ecore://schema.{hint}',
            candidates)

    def describe_type(self, type_id):
        try:
            return self.types[self._resolve_type_id(type_id)]
        except TypeLookupError as exc:
            return {'found': False, 'query': type_id, 'message': str(exc),
                    'suggestions': [{'id': key, 'name': self.types[key]['name']} for key in exc.candidates],
                    'schema_resource': 'ecore://schema'}

    def _title(self, node):
        a = node['attributes']
        for key in ('name', 'id', 'description'):
            if key in a and a[key]['value']:
                return str(a[key]['value'])
        return node['explicit_id'] or node['fragment']

    def _url(self, item_id):
        base = self.cfg['server'].get('citation_base_url')
        return f'{base.rstrip("/")}/evidence/{item_id}' if base else ''

    @staticmethod
    def _text(node):
        return ' '.join(str(x['value']) for x in node['attributes'].values())

    @staticmethod
    def _cosine(a, b):
        dot = sum(float(x) * float(y) for x, y in zip(a, b))
        aa = math.sqrt(sum(float(x) ** 2 for x in a))
        bb = math.sqrt(sum(float(y) ** 2 for y in b))
        return dot / (aa * bb) if aa and bb else 0.0

    def search_elements(self, query, type_id=None, limit=20):
        if not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError('limit must be 1..100')
        if type_id is not None:
            type_id = self._resolve_type_id(type_id)
        words = re.findall(r'\w+', query.lower())
        ranked = []
        query_vector = self._embedder.encode(query) if self._embeddings is not None else None
        for node in self.nodes.values():
            if type_id and node['type_id'] != type_id:
                continue
            title = self._title(node)
            corpus = self._text(node).lower()
            exact = query.lower() in {node['id'].lower(), str(node['explicit_id']).lower(), title.lower()}
            lexical = sum(1 for word in words if word in corpus)
            semantic = max(0.0, self._cosine(query_vector, self._embeddings[node['id']])) if query_vector is not None else 0.0
            score = 1000 if exact else lexical * 10 + round(semantic * 5, 6)
            if score:
                ranked.append((score, node['id'], node))
        ranked.sort(key=lambda row: (-row[0], row[1]))
        return {'results': [{'id': node['id'], 'title': self._title(node), 'type_id': node['type_id'],
                'source_uri': node['source_uri'], 'source_revision': self.revision, 'score': score}
                for score, _, node in ranked[:limit]]}

    def search(self, query):
        results = [{'id': self._node_to_item[row['id']], 'title': row['title'],
                    'url': self._url(self._node_to_item[row['id']])}
                   for row in self.search_elements(query, limit=20)['results']]
        terms = re.findall(r'\w+', query.lower())
        for type_id in sorted(self.types):
            if query.lower() in (type_id.lower(), self.types[type_id]['name'].lower()) or (terms and all(t in type_id.lower() for t in terms)):
                item_id = self._type_to_item[type_id]
                results.append({'id': item_id, 'title': f'Ecore type: {self.types[type_id]["name"]}',
                                'url': self._url(item_id)})
        return {'results': results[:20]}

    def fetch(self, item_id):
        if item_id in self.nodes or item_id in self._explicit_to_nodes:
            node_id, issue = self._resolve_element_id(item_id)
            if issue:
                return self._missing_evidence(item_id, issue)
            item_id = self._node_to_item[node_id]
        elif item_id in self.types:
            item_id = self._type_to_item[item_id]
        node_id = self._item_to_node.get(item_id)
        if node_id is None:
            type_id = self._item_to_type.get(item_id)
            if type_id is None:
                return self._missing_evidence(item_id, (
                    'ID is not in the loaded model snapshot. Use an ID from search or '
                    'search_elements, and check the configured model.resources and source revision.', []))
            typ = self.types[type_id]
            return {'id': item_id, 'title': f'Ecore type: {typ["name"]}',
                    'text': json.dumps({'type': typ, 'source_revision': self.revision}, ensure_ascii=False, sort_keys=True, indent=2),
                    'url': self._url(item_id),
                    'metadata': {'source_revision': self.revision,
                                 'source_uri': str(self.cfg['model']['metamodels'][0]), 'type_id': type_id}}
        node = self.nodes[node_id]
        lines = [f'Title: {self._title(node)}', f'Type: {node["type_id"]}',
                 f'Source URI: {node["source_uri"]}', f'Fragment: {node["fragment"]}',
                 f'Source revision: {self.revision}']
        for name, val in sorted(node['attributes'].items()):
            lines.append(f'{name}: {json.dumps(val["value"], ensure_ascii=False)} (set={str(val["is_set"]).lower()})')
        for edge in sorted(self.forward[node_id], key=lambda e: (e['reference'], e['index'])):
            lines.append(f'{edge["reference"]}[{edge["index"]}] -> {edge["target"]}')
        for issue in self.unresolved:
            if issue['source'] == node_id:
                lines.append(f'Unresolved {issue["reference"]}: {issue["target_uri"]}')
        return {'id': item_id, 'title': self._title(node), 'text': '\n'.join(lines),
                'url': self._url(item_id), 'metadata': {'source_revision': self.revision,
                'source_uri': node['source_uri'], 'fragment': node['fragment']}}

    def _missing_evidence(self, requested_id, issue):
        message, matches = issue
        return {'found': False, 'query': requested_id, 'id': requested_id,
                'title': 'Evidence not found', 'text': message, 'url': None,
                'metadata': {'source_revision': self.revision}, 'matches': matches}

    def _resolve_element_id(self, element_id):
        if element_id in self.nodes:
            return element_id, None
        if element_id in self._item_to_node:
            return self._item_to_node[element_id], None
        matches = self._explicit_to_nodes.get(element_id, [])
        if len(matches) == 1:
            return matches[0], None
        if matches:
            return None, ('XMI ID occurs in more than one loaded element; use a full graph ID '
                          'from search_elements.', matches)
        return None, ('Element ID is not in the loaded model snapshot. Check the configured '
                      'model.resources and source revision, or use search_elements to find '
                      'an element in this snapshot.', [])

    def neighborhood(self, element_id, direction='both', reference_types=None, depth=1, limit=100):
        if direction not in ('both', 'out', 'in') or not 0 <= depth <= 5 or not 1 <= limit <= 500:
            return {'found': False, 'query': element_id,
                    'message': 'Invalid traversal arguments: direction must be both, out, or in; '
                               'depth must be 0..5; limit must be 1..500.',
                    'source_revision': self.revision, 'matches': [],
                    'nodes': [], 'edges': [], 'unresolved': [], 'truncated': False}
        resolved, issue = self._resolve_element_id(element_id)
        if issue:
            message, matches = issue
            return {'found': False, 'query': element_id, 'message': message,
                    'source_revision': self.revision, 'matches': matches,
                    'nodes': [], 'edges': [], 'unresolved': [], 'truncated': False}
        element_id = resolved
        allowed = set(reference_types or [])
        seen = {element_id}; queue = deque([(element_id, 0)]); edges = []; truncated = False
        while queue:
            current, level = queue.popleft()
            if level >= depth:
                continue
            candidates = ([] if direction == 'in' else self.forward[current]) + ([] if direction == 'out' else self.reverse[current])
            for edge in sorted(candidates, key=lambda e: (e['source'], e['reference'], e['index'], e['target'])):
                if allowed and edge['reference'] not in allowed and edge['reference_type'] not in allowed:
                    continue
                other = edge['target'] if edge['source'] == current else edge['source']
                if other not in seen and len(seen) >= limit:
                    truncated = True; continue
                if other not in seen:
                    seen.add(other); queue.append((other, level + 1))
                if edge not in edges:
                    if len(edges) >= limit:
                        truncated = True
                    else:
                        edges.append(edge)
        return {'nodes': [self.nodes[k] for k in sorted(seen)], 'edges': edges,
                'unresolved': [u for u in self.unresolved if u['source'] in seen], 'truncated': truncated}
