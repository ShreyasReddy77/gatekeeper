# Setup: the steps only you can do

Accounts, keys and the GitHub repo are yours to create (CLAUDE.md). All free; none of these asks for a card.
If a page asks for a card, stop and tell Claude. Screen labels were written on 14 Dec 2026 and may have moved.

Keys go in `C:\Gatekeeper\.env` (already created from `.env.example`). Open it with:

```powershell
cd C:\Gatekeeper
notepad .env
```

Never paste a key into a chat, a commit or a screenshot.

## 1. NVIDIA NIM (customer simulator; Cerebras was dropped, it needs a card)

1. Go to https://build.nvidia.com, sign in, verify your phone.
2. Click **Get API Key** and copy it into `.env` after `NVIDIA_API_KEY=`.

## 2. Google AI Studio: a NEW free project (model: gemini-3.5-flash-lite)

Insider's AI Studio project is on a paid tier. Do not use its key here (D47).

1. Go to https://aistudio.google.com and sign in.
2. Click **Get API key** (left menu, or **Dashboard > API keys**).
3. Click **Create API key**, then in the project box choose **Create project**. Name it `gatekeeper`.
   Do not pick the `insider` project.
4. Copy the key into `.env` after `GEMINI_API_KEY=`.
5. Check it is free: open **Dashboard > Usage and billing** (or **Rate limit**), select the `gatekeeper`
   project. It must say **Free tier** (no billing account linked). If it shows Tier 1 or a billing account,
   stop and tell Claude.
6. On the **Rate limit** page note the requests/day for `gemini-3.5-flash-lite`. Tell Claude.

## 3. Supabase (database, approvals inbox, results)

1. Go to https://supabase.com, click **Start your project**, sign in with **GitHub**.
2. Click **New project**. Organization: your personal one (Free plan).
   - Name: `gatekeeper`
   - Database password: click **Generate a password**, then save it in your password manager. You need it
     in step 6 and it is shown only once.
   - Region: **South Asia (Mumbai)** (closest to Hyderabad).
   - Click **Create new project** and wait about 2 minutes.
3. **Project Settings** (gear icon) > **Data API**: copy the **Project URL** into `SUPABASE_URL=`.
4. **Project Settings > API Keys**: open the **Legacy API keys** tab (anon / service_role).
   - `anon` `public` key into `SUPABASE_ANON_KEY=`.
   - `service_role` `secret` key (click **Reveal**) into `SUPABASE_SERVICE_ROLE_KEY=`. This one bypasses
     all security rules: it stays in `.env` and on the server only, never in the front end.
5. Click **Connect** (top bar) > **Connection string** > **Method: Session pooler**. Copy the URI.
   Use the session pooler, not "Direct connection": direct is IPv6-only on the free plan and fails on most
   home networks and on Render.
6. Paste it after `SUPABASE_DB_URL=` and replace `[YOUR-PASSWORD]` with the password from step 2.
   It looks like `postgresql://postgres.abcd...:PASSWORD@aws-0-ap-south-1.pooler.supabase.com:5432/postgres`.

Free projects pause after 7 days without activity; a daily GitHub Action will prevent it later (D53).

## 4. Render: not needed

The live backend was dropped (G16), so nothing is hosted on Render. Skip this step.

## 5. Vercel: put the site online (ticket #10)

Vercel builds the site from GitHub and serves the finished pages. The build reads the results from Supabase once,
so the two Supabase values below exist only during the build and never reach a visitor's browser.

Before you start, open `.env` (see the top of this file) and keep it open: you copy two values from it.

1. Go to https://vercel.com/signup, choose **Hobby**, then **Continue with GitHub**. (Skip if you already have it.)
2. Go to https://vercel.com/new. Under **Import Git Repository**, find `gatekeeper` and click **Import**.
   If it is not listed (the repo is private): click **Adjust GitHub App Permissions** (or **Configure GitHub
   App**), choose **Only select repositories**, add `gatekeeper`, **Save**, and come back.
3. On **Configure Project**:
   - **Project Name**: `gatekeeper`.
   - **Root Directory**: click **Edit**, pick the `web` folder, click **Continue**. This matters: the site lives
     in `web/`, not at the top of the repo.
   - **Framework Preset**: it should now say **Next.js**. Leave **Build and Output Settings** as they are.
4. Open **Environment Variables** and add exactly two:
   - `SUPABASE_URL`: the `SUPABASE_URL` value from `.env`, **cut down to `https://abcdefgh.supabase.co`**: nothing
     after `.co`, no `/rest/v1/`, no closing `/`. (Your `.env` value ends in `/rest/v1/`. The site adds `/rest/v1`
     itself; with it twice the build fails.)
   - `SUPABASE_ANON_KEY`: the `SUPABASE_ANON_KEY` value from `.env`. This is the public key: it can only read the
     results table.
   - Never add `SUPABASE_SERVICE_ROLE_KEY` (it bypasses every security rule) or `GATEKEEPER_PRACTICE` (it builds
     the site with practice data).
5. Click **Deploy** and wait about 2 minutes, until you see **Congratulations**.
   If the build fails with `Supabase setup_results: HTTP ...`: first check the two values from step 4
   (**Settings** > **Environment Variables**). If they are right, the free Supabase project is probably paused
   (it pauses after 7 days idle): open https://supabase.com/dashboard, open `gatekeeper`, click
   **Restore project**, wait for it, then in Vercel open **Deployments**, the failed one, **...** > **Redeploy**.
   Any other error: copy the last 20 lines of the build log to Claude.
6. Click **Continue to Dashboard**. Under **Domains** copy the short address, like
   `https://gatekeeper-xyz.vercel.app`, and paste it to Claude. Share only this one:
   the long per-deployment addresses ask visitors to log in to Vercel.

From now on every push to `main` rebuilds the site by itself. New results in Supabase show up only after a rebuild:
**Deployments** > newest > **...** > **Redeploy**.

## 6. GitHub repo

1. Go to https://github.com/new.
2. Repository name: `gatekeeper`. Private for now (it goes public at the ship gate, ticket #11). Leave
   **Add a README**, **.gitignore** and **licence** all unticked, so the repo is empty.
3. Click **Create repository**. Do not push yet; Claude will tell you when (you run the push).

## 7. Run the check

```powershell
cd C:\Gatekeeper
uv run python -m gatekeeper.check
```

Each line says OK, MISSING (key not in `.env` yet) or FAIL (with a hint). The tau2 line needs no key and
should already say `50 tasks`. Each run makes one tiny call per model (a few tokens of free quota).

## 8. Phoenix tracing (local, when needed)

Phoenix's server is a big package, so it is not in the project; `uvx` downloads and runs it on its own
(about 1 minute the first time). Checked 14 Dec 2026 with arize-phoenix 23.0.0.

```powershell
uvx --from arize-phoenix phoenix serve
```

Then open http://localhost:6006. Stop it with Ctrl+C. Traces are kept in your user folder between runs.
