# Model loading and identities

The required TOML configuration selects files independently of their suffix:

```toml
[model]
metamodels = ["tests/fixtures/iso-fixture.ecore"]
resources = ["tests/fixtures/iso-process.xmi", "tests/fixtures/iso-transactions.custom"]
allowed_roots = ["tests/fixtures"]
source_revision = "synthetic-iso-v1"

[server]
host = "127.0.0.1"
port = 8000
citation_base_url = "https://starlord.perdl.com:8443"

[retrieval]
mode = "keyword"
```

The config path is relative to the caller's current directory. File paths inside it are relative to the config directory. `allowed_roots` limit local resources. Optional `[model.uri_mappings]` maps logical URI prefixes to local paths under the first allowed root. Missing entry files fail at startup. Missing cross-file targets appear in the schema's `unresolved_references` list with their original URI.

A graph ID combines the resource URI with an explicit XMI or Ecore ID, or a URI fragment when no ID exists. Duplicate IDs in different files remain distinct. Containment fragments can change if objects move or ordered lists change. `source_revision` is separate from the graph ID. Search/fetch item IDs are opaque hashes of revision and source locator.

The loader decodes Ecore enum values using each enum member's declared XML literal before loading model instances. For example, ISO 20022 `registrationStatus="Registered"` is returned as `"Registered"`. An omitted status with the metamodel default is returned as `"Provisionally Registered"` with `is_set: false`; an explicit value has `is_set: true`. Restart the server after upgrading to rebuild its in-memory snapshot and search index.

For another model, create a second TOML file with its metamodels and resources and pass that file to the same launcher.

```mermaid
flowchart LR
  A[TOML configuration] --> B[PyEcore ResourceSet]
  B --> C[Read-only nodes and typed edges]
  C --> D[Search index]
  C --> E[Bounded traversal]
  D --> F[MCP search and fetch]
  E --> G[MCP neighborhood]
```

## Troubleshooting

- If startup reports a missing metamodel or resource, check the path relative to the TOML file and ensure it is inside an allowed root. Start with `fixture.toml` to confirm the installation.
- If a package cannot be resolved, include the Ecore file that defines its namespace URI in `model.metamodels`. Subpackages are registered by namespace URI when the server starts.
- If `unresolved_references` contains a target URI, check that the target file exists under an allowed root. Add a `[model.uri_mappings]` entry when the XMI uses a logical URI prefix.
- If a custom suffix fails to parse, confirm the content is XML/XMI. The resource reader is chosen independently of the suffix.
- If an enum attribute is unexpectedly `null`, compare its XML value with the Ecore enum's declared `literal` and confirm the running server was restarted after the enum-decoding fix. Check the PyEcore version in the runtime environment when investigating a separate deployment.
- If semantic mode fails during startup, install `.[semantic]`, place the embedding model in the local model cache, and set `retrieval.embedding_model` to that local model. The server reports initialization failures instead of silently falling back to keyword search.
