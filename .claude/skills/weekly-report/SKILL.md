---
name: weekly-report
description: The whole weekly routine for one site. Light SEO scan, GEO check, traffic and Search Console, then a one-page report with next week's actions. Usage /weekly-report https://example.com
argument-hint: "<url>"
---

Weekly SEO and GEO routine for $0. It takes several minutes. Reply in the user's language.

1. In parallel: the **seo-auditor** agent on $0 with 30 pages, the **geo-auditor** agent on $0, the **ga4-analyst** and **search-console-analyst** agents on the last 7 days against the 7 before. An agent whose connection is missing reports it and stops, the others continue.
2. Then the **seo-reporter** agent writes `reports/weekly-<domain>-<YYYY-MM-DD>.md` from their reports and last week's one.
3. Answer with the 5 headline numbers, the 5 actions for next week and the report path.
