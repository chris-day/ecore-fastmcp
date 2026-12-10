# MCP tools

All five tools are read-only. `ecore://schema` returns the package/type index and snapshot revision.

| Tool | Input | Result |
| --- | --- | --- |
| `search` | `query: string` | `{results: [{id, title, url}]}` |
| `fetch` | `id: string` | `{id, title, text, url, metadata}`; missing IDs also include `found: false` |
| `describe_type` | `type_id: string` | Ecore class, superclasses, features |
| `search_elements` | `query`, optional `type_id`, `limit` | Ranked graph nodes and locators |
| `get_neighborhood` | `element_id`, optional `direction`, `reference_types`, `depth`, `limit` | Nodes, canonical directed edges, unresolved links, truncation status |

`search` and `fetch` return the same JSON object in MCP `structuredContent` and text content. Exact ID/name matches rank first. Keyword search is default. To enable local semantic ranking, set `retrieval.mode = "semantic"` and `retrieval.embedding_model` to a locally installed Sentence Transformers model. Install the `semantic` extra first. A missing local model causes startup to fail with an initialization error.

Unknown `search_elements.type_id` values and invalid search limits remain tool errors. `describe_type` returns `found: false`, a message, and similar class names when the requested class does not exist. `fetch` and `get_neighborhood` return `found: false` with an explanation for missing or ambiguous IDs; `get_neighborhood` does the same for invalid direction or bounds. A missing `fetch` result has `url: null` and must not be cited. Limits: search 1–100; neighborhood depth 0–5 and nodes 1–500.

`get_neighborhood.element_id` accepts a full graph ID from `search_elements`, an evidence ID from `search`, or a unique `xmi:id` in the configured resources. For a `found: false` result, check `model.resources` and `source_revision` in the active configuration. An ID in another ISO 20022 file cannot be traversed until that file is part of the loaded snapshot. For example, `_PUEsJNp-Ed-ak6NoX_4Aeg_-1848007020` occurs in the local `DemoBP-BT-Dump.iso20022.xml.iso20022` file, while the default HTTPS configuration loads `20260904_ISO20022_2013_eRepository.iso20022`.

`fetch.id` accepts an evidence ID from `search`, a full graph ID from `search_elements`, a unique `xmi:id`, or a full Ecore type ID from `ecore://schema`. Successful graph and XMI lookups return the canonical evidence ID and URL. An unknown ID returns `found: false` with `url: null`. The HTTP `/evidence/{item_id}` route continues to return 404 for unknown IDs.

For `describe_type` and the optional `search_elements.type_id`, use a class name such as `BusinessTransaction`, or the full ID from `ecore://schema`, such as `urn:iso:std:iso:20022:2013:ecore#BusinessTransaction`. Standard Ecore fragment spelling (`#//BusinessTransaction`) is also accepted. A name shared by multiple packages requires the full ID. The server's initialization instructions tell clients to inspect `ecore://schema` and distinguish conceptual terms from actual Ecore classes.
