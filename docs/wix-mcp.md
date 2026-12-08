# Platform MCP surfaces - Wix

Verified against each vendor's documentation, December 2026. This repo uses **read-only** tool sets;
create, update, publish and delete are gated (and out of scope for an audit).

## Wix

| | |
|---|---|
| Server | `https://mcp.wix.com/mcp` (`http` or `sse`) |
| Auth | Wix account OAuth, or API key + `wix-account-id` header |
| Read tools | `ListWixSites`, `CallWixSiteAPI` (read calls), documentation search/read |
| Write tools | `ManageWixSite` (create/publish sites), write `CallWixSiteAPI` calls |
| Also | **Wix Site MCP** is built into every Wix site for visitors' agents (read-only, acts as an anonymous visitor); **WebMCP** is the in-browser layer |
| Proxy | `npx -y @wix/mcp-remote@latest https://mcp.wix.com/mcp` for clients without remote MCP |
| Docs | `https://dev.wix.com/docs/overview/ai-the-wix-platform/the-wix-mcp` |

## How the audit uses them

| Source available | Behaviour |
|---|---|
| Platform MCP configured | Use the read tools listed above for live platform truth (pages, products, SEO fields, sitemap, AEO) |
| Not configured | Fall back to the public site (`dbuilder detect/pages`, `dseo audit/schema/robots`) and mark MCP-only fields `⚠️ NOT AVAILABLE` |
| Admin/analytics exports supplied | Read them via `dbuilder check`; tag them `third-party` |
| Nothing but the public site | Crawl-only audit - still useful, and the headline says what was not measured |

Tool IDs in the blueprint are logical (`doddle.tool.v1.shopify.searchCatalog` style is Shopify's;
this repo binds only the `doddle.tool.cli.*` entries). Map MCP tools at run time to whatever the host
exposes.
