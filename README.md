# Claude SEO + GEO kit

**8 Claude Code agents and 8 commands that run the SEO and GEO of a website.** Technical audit, AI visibility (can ChatGPT, Gemini, Perplexity and Google's AI read and cite you), keywords, Google Analytics 4, Search Console, articles, page updates and a weekly report.

A light kit, not an expert suite. The two audits work in 5 minutes with no extra account. Plug in your data when you want more.

[Version française](README.fr.md)

## What's inside

| Agent | What it does | Needs |
|---|---|---|
| `seo-auditor` | Crawls the site, checks titles, descriptions, H1, canonicals, noindex, broken links, structured data, images, speed, and gives a prioritized fix list | nothing (Search Console optional, to weight by traffic) |
| `geo-auditor` | Checks AI bots in robots.txt, llms.txt, structured data, answer-first content and third-party presence, then lists the prompts to track | nothing |
| `keyword-researcher` | Keyword ideas grouped by intent into a content plan. Volumes, difficulty and competitors' keywords when DataForSEO is connected | nothing (Search Console recommended, DataForSEO optional) |
| `ga4-analyst` | Traffic, channels, landing pages, key events, and the visits sent by AI assistants | Google Analytics 4 |
| `search-console-analyst` | Striking-distance queries, low CTR, question-style queries, decaying pages, indexing | Search Console |
| `content-writer` | Brief, then an article with an answer-first intro, FAQ, internal links, meta tags and JSON-LD | nothing (DataForSEO optional) |
| `page-optimizer` | Rewrites the title, description and intro of an existing page for the queries it almost ranks for | Search Console recommended |
| `seo-reporter` | The one-page weekly report: what changed, what matters, what to do next | the other reports |

| Command | Example |
|---|---|
| `/setup-check` | what is ready, what to connect |
| `/seo-audit` | `/seo-audit https://example.com 50` |
| `/geo-audit` | `/geo-audit https://example.com "Example" "running shoes"` |
| `/keyword-plan` | `/keyword-plan "trail running shoes" "United States" en example.com` |
| `/traffic-report` | `/traffic-report 28` |
| `/write-article` | `/write-article "how to choose trail running shoes"` |
| `/optimize-page` | `/optimize-page https://example.com/blog/trail-shoes` |
| `/weekly-report` | `/weekly-report https://example.com` |

You can also just ask: "audit my site", "can ChatGPT cite us?", "write an article about...". Claude picks the right agent.

## Install (5 minutes)

1. Install [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) or Up-to-date Claude Code (claude update)
2. Check Python 3.9 or newer: `python3 --version` (Windows: `py --version`, or install it from [python.org](https://www.python.org/downloads/)).
3. Get the kit:
   ```
   git clone https://github.com/iPand-AI/claude-seo-geo-kit.git
   cd claude-seo-geo-kit
   ```
4. Start Claude Code in the folder: `./start.sh` (Mac, Linux), `.\start.ps1` (Windows), or just `claude`. Trust the folder. Claude Code asks whether to use the project's MCP servers: approve the ones you will set up, the others simply stay off. No DataForSEO account? Decline it, everything else works without it.
5. Run your first audits:
   ```
   /seo-audit https://your-site.com
   /geo-audit https://your-site.com "Your brand"
   ```
   Reports land in `reports/`.

## Connect your data (optional)

| Connection | Adds | Guide |
|---|---|---|
| Search Console and Google Analytics 4 | queries, positions, CTR, indexing, traffic, AI assistant visits | [docs/setup-google.md](docs/setup-google.md) |
| DataForSEO | search volumes, difficulty, intent, live results, competitors' keywords | [docs/setup-dataforseo.md](docs/setup-dataforseo.md) |

Secrets go in a `.env` file (copy `.env.example`), never in the repository. `start.sh` and `start.ps1` load it before starting Claude Code.

## What it costs

- Claude Code: your usual plan. `/weekly-report` runs several agents and uses more than a single audit.
- Google APIs: free within Google's quotas.
- DataForSEO: optional, pay as you go. Without it, `/keyword-plan` works from Search Console and web search, without volumes. Once connected, each command makes at most 10 paid calls unless you ask for more, and Claude Code asks before each paid call.

## How it works

```
.claude/agents/      the 8 agents (one Markdown file each, easy to edit)
.claude/skills/      the 8 commands
.claude/settings.json  what runs without asking: the scripts, web search, read-only tools
.mcp.json            DataForSEO, Google Analytics and Search Console servers
scripts/             seo_scan.py and ai_robots.py, Python standard library only
reports/  content/   what the agents write
tests/               python3 -m unittest discover -s tests -v
```

Edit any agent to match your way of working: they are plain text.

## Limits, honestly

- The scan reads the raw HTML. Content built only by JavaScript is not seen, and speed is the HTML response time, not Core Web Vitals.
- The GEO audit checks whether AI engines **can** read and cite you, and where your brand appears on the web. It does not measure what they **answer**. That takes asking each AI engine the same questions regularly and reading the answers. The GEO audit gives you the prompts to track.
- AI companies add and rename their bots. The list in `scripts/ai_robots.py` links to each official page, check them if a report looks off.
- Everything is read-only. The kit never changes your site, your CMS or your Google properties.

## Windows

Use `.\start.ps1`. If an MCP server does not start, open `.mcp.json` and replace `"command": "npx"` (or `"uvx"`) with `"command": "cmd"`, then put `"/c", "npx"` (or `"/c", "uvx"`) at the start of `args`.

## About

Made by Christophe Tran. Issues and pull requests are welcome.

MIT license.
