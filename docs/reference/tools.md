# MCP tools

All five tools are read-only. `ecore://schema` returns the package/type index and snapshot revision.

| Tool | Input | Result |
| --- | --- | --- |
| `search` | `query: string` | `{results: [{id, title, url}]}` |
| `fetch` | `id: string` | `{id, title, text, url, metadata}` |
| `describe_type` | `type_id: string` | Ecore class, superclasses, features |
| `search_elements` | `query`, optional `type_id`, `limit` | Ranked graph nodes and locators |
| `get_neighborhood` | `element_id`, optional `direction`, `reference_types`, `depth`, `limit` | Nodes, canonical directed edges, unresolved links, truncation status |

`search` and `fetch` return the same JSON object in MCP `structuredContent` and text content. Exact ID/name matches rank first. Keyword search is default. To enable local semantic ranking, set `retrieval.mode = "semantic"` and `retrieval.embedding_model` to a locally installed Sentence Transformers model. Install the `semantic` extra first. A missing local model causes startup to fail with an initialization error.

Unknown element and evidence IDs, unknown `search_elements.type_id` values, and invalid bounds are tool errors. `describe_type` returns `found: false`, a message, and similar class names when the requested class does not exist. Limits: search 1–100; neighborhood depth 0–5 and nodes 1–500.

For `describe_type` and the optional `search_elements.type_id`, use a class name such as `BusinessTransaction`, or the full ID from `ecore://schema`, such as `urn:iso:std:iso:20022:2013:ecore#BusinessTransaction`. Standard Ecore fragment spelling (`#//BusinessTransaction`) is also accepted. A name shared by multiple packages requires the full ID. The server's initialization instructions tell clients to inspect `ecore://schema` and distinguish conceptual terms from actual Ecore classes.
