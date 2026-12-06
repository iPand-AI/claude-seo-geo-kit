---
name: seo-audit
description: Technical and on-page SEO audit of a website with a prioritized fix list. Usage /seo-audit https://example.com [max pages]
argument-hint: "<url> [max-pages]"
context: fork
agent: seo-auditor
background: false
---

Audit the website $0. Maximum pages to scan: $1 (use 50 if empty).

Follow your process: scan, weight by traffic if Search Console data is available, prioritize, write the report in reports/, then answer with the 5 most important fixes and the report path.
