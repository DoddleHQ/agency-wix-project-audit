# DoddleOS — Agency Website Builder Project Audit

Standalone, agent-agnostic skill pack for running a **full 360° project audit** on a **Wix** site and turning it into an executable work pack.

## What's in this repo

| Path | Contents |
|---|---|
| `.claude/skills/` | **74 skills** — 1 sitebuilder orchestrator (`wix-project-audit`), 32 SEO/GEO, 5 Local, 30 Social, 5 Ecommerce, 1 Content |
| `.claude/agents/` | **18 agents** (SEO, GEO, Local, Social, Ecommerce roles), de-duplicated across packs |
| `.opencode/commands/` | **22 slash commands** in four groups: `seo` (10), `geo` (6), `ecommerce` (5), `agency` (1) |
| `platform.yaml` | Platform manifest for **Wix**: fingerprint, MCP endpoint, tools, extra checks |
| `verticals/` | Optional industry manifests (apparel, beauty, home-goods, food-beverage, b2b-wholesale, subscription) + `_TEMPLATE` |
| `scripts/` | Four stdlib-only toolkits: `dbuilder` (new), `dseo`, `dsocial`, and the `check-links.py` dev check |
| `docs/wix-mcp.md` | Verified MCP endpoints and read-only tool sets for the three platforms |

**No platform or vertical is assumed.** `dbuilder detect` fingerprints the site, then the matching
manifest in `platform.yaml` adds its checks. If nothing matches, the audit runs core-only.

No client data, exports, drafts or audit reports are included in this repository.

## The product skill

`wix-project-audit` (`agency.wix.full-audit`) covers the whole engagement:

1. Frame the property, windows, goal and missing sources; fingerprint the platform and classify the vertical.
2. Validate intake with `dbuilder check` (including GSC row-cap detection).
3. Measure Platform, Crawl, Search, Local, GEO, Content and Social layers.
4. Write a frozen evidence record with tagged evidence classes.
5. Build the execution pack (issue register, decision log, playbooks, baseline, changelog).
6. Build the content/social workstream.
7. Prioritise by impact ÷ effort and verify with like-for-like re-measurement.

## Install

Run this from the folder that contains `your-project`:

```bash
git clone https://github.com/DoddleHQ/agency-wix-project-audit.git
mkdir -p your-project/.claude/skills your-project/.claude/agents your-project/.opencode/commands your-project/platforms your-project/verticals your-project/scripts
rsync -a --ignore-existing agency-wix-project-audit/.claude/skills/ your-project/.claude/skills/
rsync -a --ignore-existing agency-wix-project-audit/.claude/agents/ your-project/.claude/agents/
rsync -a --ignore-existing agency-wix-project-audit/.opencode/commands/ your-project/.opencode/commands/
rsync -a --ignore-existing agency-wix-project-audit/platforms/ your-project/
rsync -a --ignore-existing agency-wix-project-audit/verticals/ your-project/verticals/
rsync -a --ignore-existing agency-wix-project-audit/scripts/ your-project/scripts/
```

`--ignore-existing` keeps anything already in your project. Without `rsync`, use
`cp -Rn <source>/. <destination>/` (macOS `cp` exits 1 when it skips a file — harmless).

opencode reads `.claude/skills/` directly. Other hosts: `.agents/skills/` for Codex, Gemini CLI and
Antigravity CLI; `.github/skills/` for GitHub Copilot CLI. See DoddleOS
[`docs/harness-setup.md`](https://github.com/DoddleHQ/DoddleOS/blob/main/docs/harness-setup.md).

Verify:

```bash
python3 your-project/scripts/dbuilder --version
python3 your-project/scripts/dseo doctor
python3 your-project/scripts/dsocial doctor
```

## Use

```text
/agency/wix-audit https://example.com "last 28 days" "previous 28 days" enquiries
```

Drill-downs: `/seo/*`, `/geo/*`, `/ecommerce/*`.

## Toolkits

Python ≥3.9, standard library only.

```bash
python3 scripts/dbuilder detect https://example.com
python3 scripts/dbuilder pages  https://example.com
python3 scripts/dbuilder check  ./workspace
python3 scripts/dseo audit      https://example.com --json
python3 scripts/dsocial doctor
```

`dbuilder` reads only public HTML, headers, `robots.txt` and `sitemap.xml`, plus user-supplied
exports. It never changes a live site.

## Platform MCP

All three platforms ship official MCP servers - read-only tool sets are used here; create, update,
publish and delete are gated. Endpoints and verified tool names:
[`docs/wix-mcp.md`](docs/wix-mcp.md).

## Rules

- Evidence classes stay separate: `live`, `deterministic`, `third-party`, `stale`, `not available`, `decision`.
- No fabricated prices, ratings, rankings, traffic, budgets or platform limits.
- Same window and dimensions for every comparison.
- Agents may move work to `VERIFY`; only QA moves to `DONE`, with a changelog row.
- No live site change without human approval.
- Customer data returned by a platform MCP never enters the evidence record.

## Sources

- [DoddleHQ/DoddleOS](https://github.com/DoddleHQ/DoddleOS)
- [DoddleHQ/doddle-social-media-skills](https://github.com/DoddleHQ/doddle-social-media-skills)
- [Wix MCP](https://dev.wix.com/docs/sdk/articles/use-the-wix-mcp/about-the-wix-mcp)

License: MIT. Every bundled skill is MIT-licensed.
