# HTTP and direct HTTPS deployment

The local MCP URL is `http://127.0.0.1:8000/mcp`. The application also serves read-only evidence pages at `/evidence/{id}`. `server.host` and `server.port` select the listener.

For direct HTTPS, configure Uvicorn through the server's TLS fields. FastMCP serves the MCP and evidence routes from the same process.

```toml
[server]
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

Certificate and key paths are resolved at startup and passed to Uvicorn. Use a certificate valid for the configured host name, and keep the private key readable only by the server account.

A remote client connects to `https://starlord.perdl.com:8443/mcp`. HTTPS clients verify the certificate by default. The FastMCP client transport can send bearer authorization headers; the [client transport documentation](https://gofastmcp.com/docs/v3/clients/transports) describes that behavior. The installed FastMCP client verifies trusted HTTPS certificates by default.

Authentication for `/mcp` and `/evidence/` is deferred. The current direct HTTPS endpoint accepts unauthenticated requests. TLS provides encryption and server identity; authorization can be added later. Check that a client can read the schema, call tools, and open cited evidence links over HTTPS.
