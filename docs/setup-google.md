# Connect Google Analytics 4 and Search Console

The kit reads GA4 and Search Console through two open source MCP servers, read-only:

- Google Analytics: the official server from Google, [`analytics-mcp`](https://developers.google.com/analytics/devguides/MCP)
- Search Console: [`mcp-search-console`](https://github.com/AminForou/mcp-gsc) (its write tools stay off unless you turn them on)

Both run with [uv](https://docs.astral.sh/uv/getting-started/installation/). On Mac or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`. On Windows, follow the link.

The simplest path is one Google service account for both. About 10 minutes.

## Option A: one service account (recommended)

1. **Google Cloud project.** In the [Google Cloud console](https://console.cloud.google.com/), create a project (or pick one) and note its **project ID**.
2. **Turn on three APIs** in that project: Google Analytics Admin API, Google Analytics Data API and Google Search Console API. With the gcloud CLI:
   ```
   gcloud services enable analyticsadmin.googleapis.com analyticsdata.googleapis.com searchconsole.googleapis.com --project=YOUR_PROJECT_ID
   ```
3. **Service account.** IAM and admin, then Service accounts, then Create service account (for example `claude-seo-kit`). No project role is needed. Open it, then Keys, Add key, JSON. Keep the downloaded file **outside this folder** (for example in a `keys` folder in your home directory). If your organization blocks key creation, use option B.
4. **Give it access to GA4.** In Google Analytics: Admin, Property access management, the + button, then add the service account email (it ends with `iam.gserviceaccount.com`) with the **Viewer** role.
5. **Give it access to Search Console.** In Search Console: Settings, Users and permissions, Add user, the service account email, permission **Full**.
6. **Fill in `.env`** (copy `.env.example` to `.env` first):
   ```
   GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/your-key.json
   GOOGLE_CLOUD_PROJECT=your-project-id
   ```
   Use an absolute path, without `~` or `$HOME`.
7. **Start Claude Code** with `./start.sh` (or `.\start.ps1` on Windows), approve the `google-analytics` and `search-console` servers, then type `/setup-check`.

## Option B: your own Google account (OAuth)

- **GA4.** Install the [gcloud CLI](https://cloud.google.com/sdk/docs/install), then run:
  ```
  gcloud auth application-default login --scopes="https://www.googleapis.com/auth/analytics.readonly,https://www.googleapis.com/auth/cloud-platform"
  ```
  Put the credentials path the command prints in `GOOGLE_APPLICATION_CREDENTIALS`, and your project ID in `GOOGLE_CLOUD_PROJECT`.
- **Search Console.** In the Google Cloud console, create an OAuth client ID of type **Desktop app** (APIs and services, Credentials) and download its JSON. Then in `.env`:
  ```
  GSC_SKIP_OAUTH=false
  GSC_OAUTH_CLIENT_SECRETS_FILE=/absolute/path/to/client_secret.json
  ```
  The first Search Console call opens your browser to sign in. The token is kept for the next calls.

## Troubleshooting

- `/mcp` shows the status of each server. A server that fails right away usually means uv is not installed, or a path in `.env` is wrong.
- "Permission denied" or empty data: check that the service account email was added to the GA4 property and to the Search Console property.
- Windows: if a server does not start, open `.mcp.json` and replace `"command": "uvx"` with `"command": "cmd"`, then put `"/c", "uvx"` at the start of `args`.
