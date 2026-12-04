# Privacy and browser requests

This site uses native Zensical cookie settings with **Accept**, **Reject**, and **Manage settings** actions. The optional GitHub repository category starts unchecked. The footer's **Change cookie settings** link reopens the controls. Zensical stores the visitor's selection in browser storage for later visits.

| Browser request | Origin and trigger | Consent behavior |
| --- | --- | --- |
| Pages, favicon, stylesheets, JavaScript, and search index | Documentation site origin, when a page is opened | Required site assets; served locally |
| Fonts | System font fallback | No Google Fonts request |
| GitHub repository facts such as stars and forks | `api.github.com`, after the visitor enables the GitHub category | The theme's repository request is gated by the saved GitHub consent setting |
| GitHub repository and license links | `github.com`, only when a visitor follows a link | User-triggered navigation |
| Other linked sources, including FastMCP and ISO 20022 | Their own sites, only when a visitor follows a link | User-triggered navigation |
| Analytics, advertising, comments, and embeds | None configured | No optional requests or cookies for these services |

The built pages reference only local scripts and stylesheets and use a locally copied favicon. The site does not automatically load external scripts, fonts, images, or embeds. The repository widget's JavaScript contains a GitHub API request, but checks the GitHub consent setting before making it. No analytics service is configured.

This page describes the current site output. It is not a legal compliance determination. Hosting logs, CDN behavior, and future services depend on the publication setup; review them and update this page and the consent configuration if they change.
