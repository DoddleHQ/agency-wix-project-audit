---
description: On-site search and merchandising audit
---

**Skill**: Activate `ecommerce-search`.
**Toolkit**: `python3 scripts/dshop catalog <url>`, `python3 scripts/dseo schema <url>`.
**Live data**: `doddle.tool.v1.shopify.searchCatalog` (optional), `doddle.tool.v1.gsc.getSearchAnalytics`, `doddle.tool.v1.ga4.getReport`.

## Workflow

1. **Frame.** Get the store URL, the page or funnel step, the window and the goal.
2. **Measure.** Run the deterministic commands and read the envelope before writing anything.
3. **Review.** Apply the skill's checklist; keep `live`, `deterministic`, `third-party`, `advisory` and `NOT AVAILABLE` separate.
4. **Prioritise.** Impact ÷ effort, with the evidence for each item.
5. **Verify.** State how each fix will be re-measured like-for-like.

## Output

Headline · key evidence with classes · findings table · prioritised fixes · data sources · one next command.

Expected arguments: url window
Arguments supplied: $ARGUMENTS
