# Installed DoddleOS skills and commands

**Updated:** 2026-12-09 · Sources:
- [DoddleHQ/DoddleOS](https://github.com/DoddleHQ/DoddleOS) - SEO/GEO v0.3.0, Local v1.0.0, Ecommerce, partial Marketing
- [DoddleHQ/doddle-social-media-skills](https://github.com/DoddleHQ/doddle-social-media-skills) - Social v0.1.0

opencode reads `.claude/skills/` directly. Slash commands live in `.opencode/commands/`, grouped
`seo`, `geo`, `ecommerce`, `agency`.

**74 skills · 22 commands · 18 agents · 3 product toolkits** (73 bundled + 1 custom skill)

| Pack | Version | Skills | Agents | Commands | Toolkit |
|---|---|---:|---:|---:|---|
| `doddle-seo-geo-skills` | 0.3.0 | 32 | 5 | 16 (seo, geo) | `dseo` v0.3.0 |
| `doddle-local-skills` | 1.0.0 | 5 | 6 | 0 | - |
| `doddle-social-media-skills` | 0.1.0 | 30 | 5 | 0 | `dsocial` v0.1.0 |
| `doddle-ecommerce-skills` | 1.5.1 (skill) | 5 | 5 | 5 (ecommerce) | - |
| `doddle-marketing-skills` (partial) | 1.5.1 (skill; pack 1.6.0) | 1 (`content-strategy`) | 0 | 0 | - |
| **custom (this workspace)** | 1.0.0 | 1 (`wix-project-audit`) | 0 | 1 (agency) | `sitebuilder_audit.py` v0.1.0 |

The per-pack agent counts add up to more than 18 because `copywriter`, `email-wizard` and
`seo-specialist` ship in more than one pack; they are installed once, so 18 files are unique.

The Social pack's `common/` references were installed as `.claude/skills/social-common/` so they do
not overwrite the SEO/GEO pack's `common/` files. No social skill references `../common/`.

## Platforms

`platforms/{wix,squarespace,webflow}/manifest.yaml` - fingerprint markers, MCP endpoint, verified
read tools and platform checks. Details in `docs/wix-mcp.md`.

## Toolkits

- `scripts/dbuilder` → `python3 scripts/dbuilder detect|pages|check|report`
- `scripts/dseo` → `python3 scripts/dseo <command> --json`
- `scripts/dsocial` → `python3 scripts/dsocial <command>`
- `scripts/check-links.py` → repo link check (dev)

Smoke tests:

```bash
python3 scripts/dbuilder --version
python3 scripts/dseo doctor
python3 scripts/dsocial doctor
python3 -m pytest tests -q
```
