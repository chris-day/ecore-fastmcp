# EMF GraphRAG MCP server

Read-only PyEcore model retrieval over Streamable HTTP MCP. The primary configuration loads the ISO 20022 Ecore metamodel and e-Repository downloaded from [ISO 20022](https://www.iso20022.org/iso20022-repository/e-repository). Model files stay local and are ignored by Git.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test,docs]'
ksh scripts/download-iso20022.ksh
ksh scripts/test.ksh
ksh scripts/run-server.ksh --config iso20022.toml
```

Connect an MCP client to `http://127.0.0.1:8000/mcp`. Use `fixture.toml` for fast synthetic tests. The full ISO snapshot can take several minutes to load before the server begins listening. Run the opt-in full HTTP smoke test with `RUN_ISO_FULL=1 ksh scripts/test.ksh -q tests/test_iso_full.py`. The [Zensical documentation](docs/index.md) covers model downloads, configuration, tools, and HTTPS deployment. Build it with `ksh scripts/docs.ksh build --strict`.

The run command prints startup phases and elapsed time to standard error. During long model-loading phases it prints a heartbeat every 30 seconds by default. Set `server.startup_heartbeat_seconds` to a positive number to change the interval, or `"never"` to disable heartbeat lines.

For direct HTTPS on port 8443, use `ksh scripts/run-server.ksh --config iso20022-https.toml` with the current unauthenticated deployment setting. The certificate paths are in that configuration.

## Optional systemd integration

Use `Type=notify` and `NotifyAccess=main` with the foreground server command.
Allow enough `TimeoutStartSec` for a cold start. Startup phases appear in
`systemctl --user status mcp-ecore.service`. Readiness follows ASGI startup
and listener binding. Shutdown reports draining before Uvicorn closes
connections.
Use `journalctl --user -u mcp-ecore.service -f` for logs.
Without `NOTIFY_SOCKET` the normal standalone launch path is unchanged.
