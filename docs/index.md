# Quickstart

This Linux server loads Ecore metamodels and EMF XML/XMI resources into one read-only snapshot and exposes it over Streamable HTTP MCP.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test,docs]'
ksh scripts/download-iso20022.ksh
ksh -n scripts/*.ksh
ksh scripts/test.ksh
ksh scripts/run-server.ksh --config iso20022.toml
```

The download script fetches the metamodel and dated e-Repository from the [official ISO 20022 e-Repository page](https://www.iso20022.org/iso20022-repository/e-repository). The files under `models/` remain local and are ignored by Git. See [ISO 20022 model setup](tutorials/iso20022.md) for the exact source URLs and snapshot details.

Use `http://127.0.0.1:8000/mcp` in a local MCP client. The small automated fixture uses `--config fixture.toml`. Stop one server before starting the other on port 8000. Use `ksh scripts/docs.ksh serve` for a preview and `ksh scripts/docs.ksh build --strict` to validate these docs.

To start the ISO 20022 server with direct HTTPS, run this from the project root:

```sh
ksh scripts/run-server.ksh --config iso20022-https.toml
```

Connect the client to `https://starlord.perdl.com:8443/mcp`. The TLS certificate and key paths are set in `iso20022-https.toml`; see [HTTP and direct HTTPS deployment](operations/deployment.md) for the configuration.

Tested on Python 3.14.4 with PyEcore 0.15.2, FastMCP 4.2.6, and Zensical 0.1.5.

## Find your next step

- [Query the ISO 20022 model](tutorials/iso20022.md) to download and explore the official e-Repository.
- [Explore Business Transaction competency questions](tutorials/business-transaction-competency-questions.md) for model discovery, diagrams, and quality assessment.
- [Connect Deep Research](how-to/deep-research.md) to use `search` and `fetch` as citable tools.
- [Review model loading](reference/models.md) and [MCP tools](reference/tools.md) for configuration and API details.
- [Operate direct HTTPS](operations/deployment.md) and [review browser requests](operations/privacy.md) before publication.
