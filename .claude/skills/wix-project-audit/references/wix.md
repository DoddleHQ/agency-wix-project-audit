# Wix / Wix Studio

Verified against Wix developer documentation, December 2026.

## Detection

`dbuilder detect` looks for `parastorage.com`, `wixstatic.com`, `wix-code`, `wix-image`,
`wix-warmup-data`, or the `x-wix-request-id` header. A Wix site is often served from
`*.wixsite.com` or a custom domain behind Wix's CDN.

## MCP

| Server | Endpoint | Auth |
|---|---|---|
| **Wix MCP** (account/build) | `https://mcp.wix.com/mcp` (`http` or `sse`) | Wix account OAuth, or API key + `wix-account-id` header |
| **Wix Site MCP** (built into every Wix site) | on the site itself | none - acts as an anonymous visitor, read-only |
| **Wix WebMCP** | in-browser layer on the Site MCP | none |

Wix MCP tools: `ListWixSites`, `CallWixSiteAPI`, `ManageWixSite`, plus documentation search/read
tools. Clients without remote MCP support use the proxy
`npx -y @wix/mcp-remote@latest https://mcp.wix.com/mcp`.

## What to audit (read-only)

- **Pages** - published and hidden pages, page titles, meta descriptions, URL structure, redirects.
- **SEO** - Wix's per-page SEO settings vs what is rendered; canonical tags; structured data.
- **Commerce** (Wix Stores) - products via `CallWixSiteAPI` read calls or an Admin export; variants,
  images, descriptions, out-of-stock, collections.
- **Blog / CMS** - collections, item URLs, pagination, duplicate content.
- **Performance** - Wix bundles a lot of JavaScript; report lab vs field separately.
- **Analytics** - Wix Analytics (traffic, acquisition), GA4, Search Console.
- **Local** - Wix locations / GBP if a physical business.

## Rules

- `ManageWixSite` creates and publishes sites - **never** in an audit.
- API-key auth sends `Authorization` and `wix-account-id` headers; keep both in the harness config,
  never in the repo.
- The Site MCP is a visitor view: it shows what AI agents see, which is useful for GEO evidence.
