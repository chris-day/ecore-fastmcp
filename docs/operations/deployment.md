# HTTP and direct HTTPS deployment

The local MCP URL is `http://127.0.0.1:8000/mcp`. The application also serves read-only evidence pages at `/evidence/{id}`. `server.host` and `server.port` select the listener.

For direct HTTPS, configure Uvicorn through the server's TLS fields. FastMCP serves the MCP and evidence routes from the same process.

```toml
[server]
service_name = "mdr-fastmcp"
host = "0.0.0.0"
port = 8443
citation_base_url = "https://starlord.perdl.com:8443"

[server.tls]
certfile = "/path/to/certificate-bundle.crt"
keyfile = "/path/to/private-key.pem"
```

The complete example is `iso20022-https.toml`. From the project root, start the server with:

```sh
ksh scripts/run-server.ksh --config iso20022-https.toml
```

`server.service_name` prefixes Uvicorn startup, error, and access log lines.
For example, `service_name = "mdr-fastmcp"` produces
`mdr-fastmcp:INFO:     Started server process [101900]` (with the actual process ID).
Existing configurations default to `ecore-fastmcp`. Names must start with a letter,
contain only letters, digits, dots, underscores, or hyphens, and be at most 64
characters. The prefix is limited to Uvicorn logs; model-loading progress retains
its existing elapsed-time format.

The launcher writes elapsed-time startup progress to standard error. It reports
metamodel loading, EMF parsing, cross-file link scanning, model object counts,
reference counts, and the point at which the model is ready for the HTTP listener.
During a long phase, a heartbeat repeats the current phase every 30 seconds by
default. Set `server.startup_heartbeat_seconds` to a positive number of seconds
to change the interval, or `"never"` to disable heartbeat lines. Startup phase
messages still appear when heartbeats are disabled.
PyEcore parsing does not expose a reliable percentage, so this phase reports
elapsed time rather than a percentage. The HTTP server's own log confirms when
the listener is accepting connections.

Press Ctrl-C to stop the server. During model loading, the launcher stops its
progress reporter and exits with status 130 without a Python traceback. Once
the listener is running, Uvicorn handles graceful shutdown.

Certificate and key paths are resolved at startup and passed to Uvicorn. Use a certificate valid for the configured host name, and keep the private key readable only by the server account.

A remote client connects to `https://starlord.perdl.com:8443/mcp`. HTTPS clients verify the certificate by default. The FastMCP client transport can send bearer authorization headers; the [client transport documentation](https://gofastmcp.com/docs/v3/clients/transports) describes that behavior. The installed FastMCP client verifies trusted HTTPS certificates by default.

Authentication for `/mcp` and `/evidence/` is deferred. The current direct HTTPS endpoint accepts unauthenticated requests. TLS provides encryption and server identity; authorization can be added later. Check that a client can read the schema, call tools, and open cited evidence links over HTTPS.
