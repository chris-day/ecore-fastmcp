# PyEcore and FastMCP implementation plan

Build a read-only GraphRAG server for Linux that loads caller-supplied Ecore metamodels and EMF resources, finds relevant objects, and returns typed relationships with source evidence. Serve MCP over Streamable HTTP, using loopback HTTP for local development and HTTPS for remote clients. Use KornShell (`ksh`) for project scripts and Zensical for the developer documentation and walkthrough.

The primary use case is querying the ISO 20022 model loaded from `ISO20022.ecore` and `DemoBP-BT-Dump.iso20022.xml.iso20022`. Answer questions about business processes, business transactions, participants or roles, and linked message definitions or reusable dictionary items where the loaded snapshot contains them. Interpret Ecore as the metamodel and the EMF resource as the repository content. [ISO 20022 e-Repository](https://www.iso20022.org/iso20022-repository/e-repository) · [Business Process Catalogue](https://www.iso20022.org/understanding-iso-20022-business-process-catalogue) · [Data Dictionary](https://www.iso20022.org/understanding-data-dictionary)

The initial release includes ChatGPT Deep Research support through read-only `search` and `fetch` tools. A release passes only when Deep Research can retrieve model evidence and cite a source URL that the user can open. [OpenAI MCP guide](https://developers.openai.com/api/docs/mcp)

## 0. Reduce routine Codex approval prompts

- Open Codex at the Linux project root with workspace-write permissions. Keep `.venv`, synthetic fixtures, test output, the Zensical build, and project caches inside the checkout or an existing writable temporary directory. Run file edits, local tests, and local documentation builds with the active permissions.
- Reuse installed dependencies, local caches, and approved access. If package or embedding-model downloads need network approval, group the required downloads into one narrowly scoped setup step where the policy permits. Run subsequent tests and documentation builds from the resulting local environment.
- For interactive work, use the existing managed policy or `approval_policy = "on-request"` where the project owner controls the settings. If available and enabled by the owner, `approvals_reviewer = "auto_review"` can handle eligible requests while retaining the workspace boundary. Reuse saved approvals within their existing scope. [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference) · [Codex command rules](https://learn.chatgpt.com/docs/agent-configuration/rules)
- Request approval only when the active policy requires it, for example if a loopback test needs permission to bind, a check needs files outside the workspace, or deployment changes the HTTPS proxy, certificates, or remote access. Describe the specific action and continue independent local checks while approval is pending. Treat managed restrictions and denied requests as binding.

## 1. Confirm the project environment

- Use the Linux checkout’s `.venv/bin/python` for dependencies, tests, and the server, and `.venv/bin/zensical` for documentation. Reuse the existing environment. If it is missing, create it with `python3 -m venv .venv` during implementation. If its interpreter fails, diagnose it before replacing anything.
- Write executable `ksh` scripts with a `#!/usr/bin/env ksh` shebang. Provide `scripts/run-server.ksh`, `scripts/test.ksh`, and `scripts/docs.ksh` for launching the server, running tests, and previewing or building the docs. Resolve the checkout root from the script location, quote paths, preserve arguments, and propagate exit status. Use `exec` in the server launcher so the foreground HTTP process receives shutdown signals directly.
- Use PyEcore and the standalone `fastmcp` package with `from fastmcp import FastMCP`. Verify compatible released versions in `.venv`, record the tested versions, and declare runtime, test, documentation, and optional semantic-search dependencies in `pyproject.toml`. [FastMCP documentation](https://gofastmcp.com/docs/getting-started/welcome) · [PyEcore project](https://github.com/pyecore/pyecore)
- Provide `.venv/bin/python -m emf_graphrag --config <file>` as the module entry point. Run FastMCP with `transport="http"` and serve `/mcp`. Make the bind host and port configurable in `[server]`, defaulting to `127.0.0.1:8000`. An independently running server accepts connections from MCP clients configured with the endpoint URL. [Running FastMCP over HTTP](https://gofastmcp.com/docs/deployment/running-server#http-transport-streamable) · [MCP transports](https://modelcontextprotocol.io/specification/latest/basic/transports)

### Parameterize the model inputs

Require a TOML configuration file for each server launch. Use `model.metamodels` and `model.resources` as nonempty lists so a caller can select one or more Ecore files and one or more EMF resource entry files. Accept resource filenames with any extension or no extension. Use `model.allowed_roots` to define the local scope for model loading, `model.source_revision` for provenance, and an optional `model.uri_mappings` table for logical URI prefixes used in cross-resource references. Keep retrieval settings in a separate `[retrieval]` table.

```toml
[model]
metamodels = ["models/ISO20022.ecore"]
resources = ["models/DemoBP-BT-Dump.iso20022.xml.iso20022"]
allowed_roots = ["models"]
source_revision = "iso20022-demo-v1"

[server]
host = "0.0.0.0"
port = 8000
citation_base_url = "https://starlord.perdl.com"
```

Resolve `--config` relative to the caller’s working directory and paths within the file relative to the file’s directory. Validate the required lists and paths before starting the server. Report invalid configuration and missing entry files at startup. Report unresolved cross-file references in the loaded snapshot. Use the configured ISO 20022 files for the deployment walkthrough and a small synthetic fixture with ISO 20022 concepts for repeatable automated tests. The same executable accepts another model by selecting a different configuration file.

```ksh
ksh scripts/run-server.ksh --config /path/to/iso20022.toml
ksh scripts/run-server.ksh --config /path/to/another-model.toml
```

These are alternative launches. Stop the first server before reusing its port, or assign a separate port to the second configuration. Use `http://127.0.0.1:8000/mcp` for on-host tests and `https://starlord.perdl.com/mcp` for remote clients once the HTTPS proxy is configured.

### Deploy over HTTPS

- For remote access, terminate TLS at a reverse proxy for `starlord.perdl.com` and forward `/mcp` and any local `/evidence/` routes to the application listener. With the sample’s `0.0.0.0` bind, restrict direct access to port 8000 to the proxy and local tests through the deployment’s network controls. Configure a trusted certificate and preserve MCP request headers, response statuses, and streaming behavior through the proxy. Disable response buffering for streamed responses. [FastMCP HTTP deployment](https://gofastmcp.com/docs/deployment/http)
- Require client-compatible authentication and authorization for remote access. Keep credentials and TLS keys in deployment configuration outside the model TOML file. Validate allowed HTTP origins as required by the MCP transport and keep the upstream listener private. [MCP transports](https://modelcontextprotocol.io/specification/latest/basic/transports)

## 2. Load EMF models and build a read-only snapshot

- Load the configured Ecore files into a PyEcore `ResourceSet`. Register referenced packages and subpackages by namespace URI before loading the model resources. Enumerate every root and its contained objects across the configured resource closure. Handle cross-file proxies using explicit local URI mappings and report missing or out-of-scope targets with their original target URIs.
- Choose the parser independently of the filename suffix. Use PyEcore’s XML/XMI reader for XML/XMI-serialized EMF resources, including custom suffixes and extensionless paths. Scope factory selection to the project’s `ResourceSet`, and apply it to referenced resources as well as entry files. If a resource uses a different serialization, use its registered reader or report a format error with the affected path. Preserve original filenames and logical URIs for proxy resolution and citations. [PyEcore resource factory dispatch](https://github.com/pyecore/pyecore/blob/master/pyecore/resources/resource.py#L51-L90)
- Index types by package namespace and classifier name. Capture inheritance, declared and inherited features, attribute types, defaults, multiplicity, containment, and opposites. Read each object’s values through its metamodel. Preserve ordered multi-valued features and distinguish unset values from effective defaults where PyEcore exposes that distinction.
- Identify each object within a snapshot by its logical resource URI and explicit XMI or model ID when available, with a URI fragment as the fallback. Report the source revision separately. Document that containment fragments can change when objects move or lists are reordered. [PyEcore object traversal and URI fragments](https://github.com/pyecore/pyecore/blob/master/pyecore/ecore.py#L265-L295)
- Extract directed edges in a second pass and build forward and reverse adjacency indexes. Preserve canonical edge direction even when traversed in reverse. Track unresolved references, and finish building the snapshot before serving requests. Expose JSON-safe records instead of serializing live EObjects or proxy objects directly.

## 3. Implement retrieval and the MCP interface

| MCP capability | Contract |
| --- | --- |
| Resource `ecore://schema` | Package and type index with the snapshot revision. |
| Tool `search(query)` | Deep Research lookup. Accept one required string field, `query`. Return `{"results": [{"id": "…", "title": "…", "url": "…"}]}`. Return `{"results": []}` when there are no matches. |
| Tool `fetch(id)` | Deep Research retrieval. Accept one required string field, `id`. Return `{"id": "…", "title": "…", "text": "…", "url": "…"}` with the full text of the indexed item. An optional `metadata` object carries source revision and logical EMF provenance. |
| Tool `describe_type(type_id)` | Type definition, supertypes, and declared and inherited features including reference targets and multiplicity. |
| Tool `search_elements(query, type_id?, limit?)` | Exact ID and name matches plus ranked keyword results. In semantic mode, combine text and local embedding retrieval, retain exact-match priority, and return source evidence with every result. |
| Tool `get_neighborhood(element_id, direction?, reference_types?, depth?, limit?)` | Bounded traversal that returns nodes, typed edges, source locators, unresolved references, and a truncation indicator. |

- Implement exact and keyword lookup first. Add a configurable local embedding mode for selected fields such as `name`, `description`, and `documentation`. Start with an in-memory similarity index. Make the search mode explicit and surface embedding initialization failures when semantic mode is enabled.
- Use structured tool results and predictable ordering and errors. Bound traversal by depth and result size, track visited objects to handle cycles, and accept graph IDs and declared reference types as tool inputs. Keep model file paths in server configuration.
- Keep one in-memory snapshot per server process and exercise it through a Streamable HTTP MCP client. Expose model coverage through the schema and retrieval results. Distinguish a concept defined by the metamodel from a populated repository item and report unresolved references and retrieval truncation explicitly.

### ISO 20022 model query walkthrough

Start with `ecore://schema` or `describe_type` to discover the types and reference names declared in the loaded `ISO20022.ecore`. Inventory the populated types and resolved links in `DemoBP-BT-Dump.iso20022.xml.iso20022` before choosing named examples. Use that inventory to supply the process, transaction, and message identifiers used in the walkthrough and expected results.

| Query | Evidence to verify |
| --- | --- |
| Which business transactions are associated with this business process? | The exact process match, each linked transaction, and the typed reference path in the loaded model. |
| Which participants or business roles are modeled for this business transaction? | The transaction and each reachable participant or role, with its definition or label where available. |
| Which message definitions are linked to this transaction, and which building blocks, components, or data types does a linked definition use? | Resolved links to the exact message version and relevant definitions where present. Report absent or unresolved links within the loaded snapshot. |
| Where else is this message component or data type used? | Incoming references to the selected item and the containing message definitions where the model supplies that path. |

Use `search_elements` for exact names or identifiers and `get_neighborhood` for forward and reverse traversal. Preserve exact names, any message identifier and version supplied by the model, logical resource URIs, and source revision. Test at least one populated process-to-transaction path and document the available coverage before publishing expected answers for the other queries.

### Deep Research compatibility and citations

- Register the tools under the exact names `search` and `fetch`. Declare explicit input and output schemas, set `readOnlyHint: true`, and return each successful payload as MCP `structuredContent` and as an identical JSON-encoded MCP text content item. Assert both representations on the wire. Annotate the other read-only tools as well. [OpenAI MCP tool schemas](https://developers.openai.com/api/docs/mcp)
- Reuse the snapshot retrieval service. Index a citable item for each searchable EObject or schema definition. Use a stable opaque item ID derived from the configured model identity, revision, and logical source locator. Pass that ID unchanged from `search` to `fetch`. Render a full, deterministic text record with the type, relevant attributes, typed links, and provenance. Report unknown or inaccessible IDs as tool errors. Resolve IDs only within the authorized snapshot.
- Return the same absolute, nonempty HTTPS citation URL in `search` and `fetch` for a given item. Use an existing user-openable, revision-specific source permalink when available. Otherwise provide a read-only evidence page such as `/evidence/{id}` under a configured `server.citation_base_url`. Serve the same record and enforce the same access scope as the MCP tools. Keep logical resource URIs and revision in provenance so the evidence remains traceable to Ecore or XMI. [OpenAI citation guidance](https://developers.openai.com/api/docs/mcp#citation-behavior)
- Document how to connect the HTTPS MCP endpoint in ChatGPT and select it as a Deep Research source. Use the ISO 20022 process-to-transaction query to demonstrate `search` → `fetch` → citation. Ensure fetched evidence contains enough model links to discover and fetch the related items using the two compatibility tools. Show how to open the cited source and verify the process, transaction, and source revision.

## 4. Verify the implementation

- Build a small synthetic fixture with ISO 20022 concepts such as a business process, business transaction, role, and linked message definition, using multiple EMF roots across two resource files. Cover inherited features, a cycle, an ordered multi-valued reference, duplicate XMI IDs across files, a missing target, and an object without an explicit ID.
- Assert that all roots are indexed, cross-file links and inverse lookups work, revisions and source locators appear, unresolved links are visible, and depth and size limits produce predictable truncated results. Test exact ID priority and deterministic hybrid ranking with a test embedding provider. Smoke-test the configured local embedding model separately.
- On Linux, check the scripts with `ksh -n`. Have the test harness start the server through `ksh scripts/run-server.ksh --config <file>` on an isolated loopback port and wait for the MCP endpoint to respond. Connect by URL, discover all five tools, and read `ecore://schema`. In the fixture, find the business process by exact name, follow its typed reference path to a business transaction in the other resource, then traverse back and verify each locator against the fixture. Shut down the server at test teardown. Run the fast checks through `ksh scripts/test.ksh`, which invokes `.venv/bin/python -m pytest`.
- Run the MCP smoke test through the HTTPS proxy with certificate verification enabled. Confirm an authorized client can read the schema and call the tools, an unauthenticated request is denied, and any streamed response used by the chosen client reaches it through the proxy.
- Validate the advertised `search` and `fetch` schemas and read-only annotations. Check an empty search, an unknown ID, matching search and fetch identifiers and URLs, equivalent structured and text payloads, and authorization on citation links. In ChatGPT Deep Research, run the process-to-transaction query using a named process verified in the deployed ISO 20022 snapshot. Confirm the answer cites the returned evidence URLs, and open those links as an authorized user to verify the records and source revision.
- Launch with a second configuration that selects a different metamodel and resources. Assert that the returned schema and search results reflect that configuration. Test config-relative paths from a different working directory, paths containing spaces, and a missing configured entry file.
- Load equivalent EMF XML/XMI fixtures under `.xmi`, `.xml.iso20022`, an arbitrary suffix, and no suffix. Verify that entries and cross-file targets load and retain their configured locators. When the ISO 20022 source files are available in the deployment checkout, smoke-test the sample configuration.

## 5. Build the Zensical documentation

- Add `zensical.toml` at the project root and Markdown sources under `docs/`. Set explicit navigation for Quickstart, Model loading and identities, MCP tools, HTTP and HTTPS deployment, Deep Research integration, and Querying the ISO 20022 model. Document Linux and ksh setup, the configuration fields, how to launch a different model, MCP endpoint URLs and client settings, TLS and authentication setup, search and fetch examples, citation URL configuration, source revision and ID behavior, and troubleshooting for missing packages, unresolved references, and embeddings.
- Include a Mermaid diagram of the load, search, and traversal flow. Publish the model-backed process-to-transaction example with an expected answer and citations verified against the configured ISO 20022 files. Label automated fixture examples separately.
- Preview with `ksh scripts/docs.ksh serve` and validate with `ksh scripts/docs.ksh build --strict`. The wrapper runs `.venv/bin/zensical` from the project root and forwards the supplied arguments. Check that navigation works, the diagram renders, and the walkthrough matches the verified server behavior. [Zensical site setup](https://zensical.org/docs/create-your-site/) · [Zensical strict build](https://zensical.org/docs/usage/build/)

## Acceptance criteria

- On Linux, the ksh wrapper starts the MCP server from `.venv`. A separate client connects to `/mcp` over loopback HTTP, reads the schema, and calls all five tools. The same checks pass over HTTPS with certificate verification and authorized access.
- The initial release exposes read-only `search(query)` and `fetch(id)` with the OpenAI compatibility schemas. A ChatGPT Deep Research run uses those tools to answer the ISO 20022 process-to-transaction query and cites working URLs for the retrieved evidence.
- Two TOML configurations load distinct metamodels and resource sets using the same executable. Each exposes the expected schema, objects, and source revision.
- Against the configured ISO 20022 snapshot, the walkthrough locates a documented business process, retrieves its linked transactions, and reports the typed reference path, source URI, and revision. The automated fixture independently verifies cross-resource traversal and reporting of unresolved references and truncated results.
- Model fidelity, lexical retrieval, and semantic retrieval checks pass. The Zensical site builds in strict mode and its ISO 20022 walkthrough reproduces the verified model query.
