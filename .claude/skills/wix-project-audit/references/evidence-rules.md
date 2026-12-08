# Evidence rules for a sitebuilder audit

## Classes (keep them separate)

| Class | Meaning | Example |
|-------|---------|---------|
| `live` | a tool answered in this session | GSC MCP query data, Wix `CallWixSiteAPI` read |
| `deterministic` | a toolkit computed it from fetched evidence | `dbuilder detect`, `dseo` technical signals |
| `third-party` | an export someone else produced | GA4 CSV, a product export from the platform |
| `stale` | older than the measurement window | last quarter's GSC export |
| `not available` | no source exists | inventory counts without an admin export |
| `decision` | a human chose it | "we will not pursue paid ads this quarter" |

Never blend a `live` metric into a deterministic score, and never turn `not available` into `0`.

## Platform-specific traps

- Fingerprints are **heuristics**. Confirm the platform with the client's admin login or MCP before
  asserting it; say "fingerprint suggests" when confidence is medium.
- Platform MCP calls run with **the user's own permissions**. A tool that can write is still a write
  even if you only meant to read - use the read tools.
- Commerce MCP tools (Wix) can create and update live products. Never in an audit.
- Customer data returned by an MCP (names, emails, addresses) never goes into the evidence record.
  Cite counts.
- A template change is not a performance result. Report lab and field separately.
- A paid add-on metric that is not enabled is NOT AVAILABLE - never estimate it.
