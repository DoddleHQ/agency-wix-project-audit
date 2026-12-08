# Verticals

Optional industry additions for `shopify-project-audit`. A manifest **adds** checks, sections,
tasks, page types and measurements to the core audit; it never rewrites the core evidence rules or
the report skeleton.

`shopify-project-audit` classifies the store from evidence (URL taxonomy, schema types, product
data, GBP category, query language, conversion signals), then loads the matching manifest. If the
signals disagree or nothing matches, it runs core-only and says so.

| Manifest | Use for |
|----------|---------|
| `_TEMPLATE/` | Copy this to add a vertical |
| `apparel/` | Clothing, footwear, accessories |
| `beauty/` | Cosmetics, skincare, personal care |
| `home-goods/` | Furniture, decor, housewares |
| `food-beverage/` | Food, drink, consumables |
| `b2b-wholesale/` | Trade accounts, MOQ, tiered pricing |
| `subscription/` | Recurring plans, memberships |

A manifest may declare: `extra_skills`, `extra_checks`, `extra_sections`, `extra_tasks`,
`extra_page_types`, `extra_measurement`.
