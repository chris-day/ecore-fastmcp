# Deep Research integration

Connect the public HTTPS `/mcp` URL as a custom MCP source in ChatGPT, select the source for Deep Research. The required tools are named exactly `search(query)` and `fetch(id)`.

`search` returns a source ID, title, and HTTPS URL. Pass the ID unchanged to `fetch` to retrieve the full citable text. Both responses use the same URL. Open that URL in a browser to inspect the evidence and source revision. The URL points to a read-only page served from the same snapshot.

For the configured ISO 20022 e-Repository snapshot, search for `PaymentInitiation` and choose the **BusinessComponent** item. Fetch its ID to inspect source URI, `iso20022-2013-20260904` revision, and related message components. Search and fetch `CorrectivePaymentInitiation1` to cite a corresponding **MessageComponent**. A query with no matches returns `{"results": []}`; an unknown fetch ID produces a tool error.
