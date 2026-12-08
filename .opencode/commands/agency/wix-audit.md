---
description: Full 360° audit of a Wix site — platform fingerprint, crawl, SEO/GEO, Search Console, local, content and social, ending in an executable work pack
---

**Skill**: Activate `wix-project-audit` (id `agency.wix.full-audit`).
**Toolkit**: `python3 scripts/dbuilder detect|pages|check <target>`, `python3 scripts/dseo audit|schema|robots|gsc-import`, `python3 scripts/dsocial`.
**Live data**: Wix MCP (`ListWixSites`, `CallWixSiteAPI`, docs search), `doddle.tool.v1.gsc.getSearchAnalytics`, `doddle.tool.v1.ga4.getReport`.

## Prerequisites

- The site must be publicly reachable.
- Search Console is optional: without it, ask for a Performance export and run `dseo gsc-import`; if neither exists the audit is crawl-only and says so in the headline.
- Platform MCP access is optional; without it, use the public site and the client's exports and mark MCP-only fields NOT AVAILABLE.

## Workflow

1. **Frame.** Site URL, both windows, goal, missing sources. Run `dbuilder detect` and load the matching `platform.yaml` manifest.
2. **Intake.** `python3 scripts/dbuilder check <workspace>`.
3. **Measure.** Platform checks, `dbuilder pages`, `dseo audit`, `dseo schema`, GSC live or export, GBP/local if physical, social via `dsocial`. Tag every number with its evidence class.
4. **Evidence record.** One frozen markdown report; never edit it during execution.
5. **Execution pack.** Issue register, decision log, playbooks, baseline, changelog.
6. **Content/social workstream.** Editorial and social calendars, GBP plan.
7. **Prioritise** by impact ÷ effort, then verify like-for-like.

## Output

Headline with evidence classes · scorecard (platform / crawl / SEO / search / local / social) · findings table · prioritised plan · data sources and what was NOT AVAILABLE · one next command.

Expected arguments: site_url window comparison_window goal
Arguments supplied: $ARGUMENTS
