# Documentation migration map

This map was recorded before moving documentation sources. The canonical documentation sources are under `docs/`; the repository root keeps only the concise README and repository files such as `LICENSE`.

| Source | Destination | Purpose |
| --- | --- | --- |
| `docs/index.md` | `docs/index.md` | Documentation landing page and quickstart |
| `docs/iso20022.md` | `docs/tutorials/iso20022.md` | Model-backed ISO 20022 query walkthrough |
| `docs/payment.md` | `docs/tutorials/payment.md` | Additional synthetic fixture walkthrough |
| `docs/deep-research.md` | `docs/how-to/deep-research.md` | Connect and use Deep Research |
| `docs/models.md` | `docs/reference/models.md` | Model configuration, identity, and loading reference |
| `docs/tools.md` | `docs/reference/tools.md` | MCP interface reference |
| `docs/deployment.md` | `docs/operations/deployment.md` | Direct HTTP and HTTPS operation |
| No existing page | `docs/operations/privacy.md` | Document consent behavior and browser request inventory |
| `/var/software/gitrepos/favicon.png` | `docs/assets/images/favicon.png` | Documentation favicon |
| `README.md` | `README.md` | Concise project entry point with documentation link |
| `LICENSE` | `LICENSE` | Canonical license; link from documentation without copying |

The GitHub Wiki remote `https://github.com/chris-day/ecore-fastmcp.wiki.git` returned “Repository not found” on 4 December 2026. No local `_Sidebar.md`, `_Footer.md`, wiki page, or wiki attachment was found. No wiki content is available to migrate, and no remote wiki content will be changed. Old flat documentation URLs are candidates for local redirects to the new section paths; the map does not imply GitHub Wiki URLs can redirect.
