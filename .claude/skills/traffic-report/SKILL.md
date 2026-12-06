---
name: traffic-report
description: Traffic report from Google Analytics 4 and Search Console, AI assistant traffic included. Usage /traffic-report [days, default 28]
argument-hint: "[days]"
---

Traffic report over the last $0 days (28 if empty), against the period before. Reply in the user's language.

1. Run the **ga4-analyst** and **search-console-analyst** agents in parallel, each with the period. If one of them reports that its connection is missing, keep going with the other and say what is missing.
2. Merge their findings into `reports/traffic-<YYYY-MM-DD>.md`: headline numbers, AI assistant traffic, search opportunities, pages to look at, and 5 actions ordered by impact.
3. Answer with the 5 actions and the report path.
