# Additional synthetic payment fixture

Run `ksh scripts/run-server.ksh --config payment.toml`, then connect an MCP client to `http://127.0.0.1:8000/mcp`.

1. Call `search` with `{"query":"PAY001"}`. Keep its opaque result ID and HTTPS URL.
2. Call `fetch` with that ID. The full text identifies `Primary payment`, type `urn:payments#Payment`, source `tests/fixtures/payments.xmi`, and revision `payment-v1`.
3. Call `search_elements` with `{"query":"PAY001"}` to obtain the graph ID. Call `get_neighborhood` with that ID and `{"depth":2}`. Its `debtor` edge leads to `Alice Ltd` in `parties.custom`; the party's inbound `debtor` references include both `PAY001` and `PAY002`.
4. Inspect `unresolved`: `PAY001` has a `missing` reference to `missing.custom#/`. Set `limit` to 1 to see `truncated: true`.
5. Open the URL returned by `search` after starting the direct HTTPS server. It renders the same record returned by `fetch`.

The two compatibility tools alone support the Deep Research evidence and citation flow; the graph tools provide the relationship inspection.
