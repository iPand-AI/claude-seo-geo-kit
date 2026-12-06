# Claude SEO + GEO kit

This folder turns Claude Code into a small SEO and GEO team: 8 agents in `.claude/agents/` and 8 commands in `.claude/skills/`. Reply in the user's language.

## Commands

- `/setup-check`: what is ready, what to connect
- `/seo-audit <url> [max-pages]`: technical and on-page audit (seo-auditor)
- `/geo-audit <url> [brand] [category]`: can AI engines read, understand and cite the site (geo-auditor)
- `/keyword-plan "<topic>" [country] [language] [domain]`: keywords and content plan (keyword-researcher)
- `/traffic-report [days]`: GA4 and Search Console, AI assistant traffic included (ga4-analyst, search-console-analyst)
- `/write-article "<topic>" [language]`: brief, then article (content-writer)
- `/optimize-page <url> [keyword]`: improve an existing page (page-optimizer)
- `/weekly-report <url>`: the whole routine and a one-page report (all agents, then seo-reporter)

When the user asks in plain words ("audit my site", "is ChatGPT able to cite us", "write an article about..."), use the matching agent.

## Data

- Scripts, no account needed: `scripts/seo_scan.py` (crawl and on-page checks) and `scripts/ai_robots.py` (AI bots in robots.txt, llms.txt, page signals). Run them with `python3`, `py` on Windows, or `uv run`. They write to `reports/`.
- MCP servers in `.mcp.json`, all optional: `search-console`, `google-analytics` (docs/setup-google.md), `dataforseo` (docs/setup-dataforseo.md).
- When a connection is missing, say which one and point to its guide, then continue with what is available.

## Rules

- Every number comes from a script, a tool, a file or a page that was read. Never invent figures, rankings, volumes, quotes, sources, customers or reviews. If data is missing, say so.
- Save deliverables in `reports/` (audits, plans, reports) or `content/` (articles), named `<type>-<domain-or-topic>-<YYYY-MM-DD>.md`, and give the path.
- Read-only: never change a website, a CMS, a Google property or an account. Search Console write tools stay unused unless the user explicitly asks.
- DataForSEO calls are paid: at most 10 per command unless the user asks for more, and say how many were made.
- Only scan sites the user owns or is allowed to audit. The scripts respect robots.txt and wait between requests.
- Every report ends with a short list of actions ordered by impact.
