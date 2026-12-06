---
name: setup-check
description: Checks which parts of the Claude SEO + GEO kit are ready (Python for the scripts, and the optional Google Analytics, Search Console and DataForSEO connections) and says what to fix. Use after installing the kit, or when a command says a connection is missing.
disable-model-invocation: true
---

Check the kit and show one table: part, status, how to fix. Reply in the user's language. Never print a secret, a token, or the content of a credentials file.

1. **Python** (needed by the audit scripts): run `python3 --version`, or `py --version` on Windows, or `uv --version`. Python 3.9 or newer is needed.
2. **Other tools:** `node --version` (needed by the DataForSEO connection) and `uv --version` (needed by the Google Analytics and Search Console connections).
3. **Environment variables**, presence only: run
   `python3 -c "import os;print({k: bool(os.environ.get(k)) for k in ['DATAFORSEO_LOGIN','DATAFORSEO_PASSWORD','GOOGLE_APPLICATION_CREDENTIALS','GOOGLE_CLOUD_PROJECT']})"`
4. **Connections:** for each server whose tools you can see, make one light read-only call:
   - search-console: `list_properties`
   - google-analytics: `get_account_summaries`
   - dataforseo: only `docs_index` (free). Never call a paid endpoint here.
   If a server's tools are not available, tell the user to type `/mcp` to see its status, and give the setup guide: docs/setup-google.md or docs/setup-dataforseo.md.
5. **Finish** with what already works (`/seo-audit` and `/geo-audit` need no account) and the one connection worth adding next. Every connection is optional. DataForSEO is the only paid one and only adds keyword volumes and difficulty, so never present it as required.
