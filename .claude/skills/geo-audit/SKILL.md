---
name: geo-audit
description: GEO audit. Can ChatGPT, Gemini, Perplexity, Claude, Copilot and Google's AI read, understand and cite this website, and what to change to be recommended. Usage /geo-audit https://example.com "Brand name" "category"
argument-hint: "<url> [brand] [category]"
context: fork
agent: geo-auditor
background: false
---

GEO audit of $0. Brand: $1 (if empty, read it from the site). Category or main offer: $2 (if empty, read it from the site).

Follow your process: access (AI bots), understanding (structured data and content), reputation (third-party pages), the 10 prompts to track. Write the report in reports/, then answer with the score card, the 5 most important actions and the report path.
