# Connect DataForSEO

DataForSEO gives the keyword agents real data: search volumes, keyword difficulty, intent, live search results and the keywords a competitor ranks for. It is pay as you go, with no subscription. See [their pricing](https://dataforseo.com/pricing).

1. **Create an account** at [app.dataforseo.com/register](https://app.dataforseo.com/register).
2. **Get your API credentials** on the [API access page](https://app.dataforseo.com/api-access). They are not your dashboard login and password.
3. **Fill in `.env`** (copy `.env.example` to `.env` first):
   ```
   DATAFORSEO_LOGIN=your_api_login
   DATAFORSEO_PASSWORD=your_api_password
   ```
4. **Install Node.js 18 or newer** if `node --version` fails: [nodejs.org](https://nodejs.org/).
5. **Start Claude Code** with `./start.sh` (or `.\start.ps1` on Windows), approve the `dataforseo` server, then type `/setup-check`.

The kit uses the official server, [`dataforseo-mcp-server`](https://www.npmjs.com/package/dataforseo-mcp-server), version 3. It has four tools: `docs_index`, `docs_list_sections` and `docs_search` to read the API documentation (free), and `api_request` to call an endpoint (paid). The kit lets the documentation tools run without asking, and asks you before each paid call. You can allow them for the session when Claude Code asks.

**Costs under control.** Each command makes at most 10 paid calls unless you ask for more, and says how many it made. Check your balance in the DataForSEO dashboard after your first runs.

**No Node.js?** DataForSEO also runs a hosted server, see [their setup guide](https://dataforseo.com/help-center/setting-up-the-official-dataforseo-mcp-server-simple-guide).

**Windows:** if the server does not start, open `.mcp.json` and replace `"command": "npx"` with `"command": "cmd"`, then put `"/c", "npx"` at the start of `args`.
