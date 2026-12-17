# Slice 07 - Deploy the site to Vercel (ticket #10)

**What it builds.** No new code. Claude rewrites SETUP.md section 5 as click-by-click Vercel steps. Shreyas
creates the Vercel project and sets the two keys. Claude then checks every page on the live URL.

**Why.** Founders open a link; they will not clone a repo. The ticket is done when the site is live, reads Supabase
with the public key only, and every page works at 360 px.

```mermaid
flowchart LR
  G[push to main<br/>GitHub] -->|webhook| V[Vercel build<br/>root web/, next build]
  S[(Supabase<br/>setup_results)] -->|anon key, once per build| V
  V --> O[static files<br/>out/] --> C[Vercel CDN<br/>gatekeeper-*.vercel.app]
  C --> U[founder's browser<br/>no keys, no Supabase calls]
```

**What Vercel hides.** It clones the repo, runs `npm install` and `next build` in `web/`, and serves the output
from its CDN. Because the site is static (`output: "export"`), the CDN only hands out files: no server runs. The
keys exist only during the build. Checked locally: neither the anon key nor the Supabase URL appears anywhere in
`web/out`.

## Decisions

| Decision | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| How to deploy | Vercel Git integration (import the repo) | Every push to `main` redeploys; preview URL per PR; no CLI | A build needs Supabase awake | **yes** |
| | `vercel deploy --prebuilt` from his laptop | Build happens where `.env` already is | Manual each time, CLI login, easy to forget | no |
| Keys in Vercel | `SUPABASE_URL` (bare, no `/rest/v1/`) + `SUPABASE_ANON_KEY`, Production and Preview | The minimum; anon can only SELECT `setup_results` (grant + RLS, G21) | none | **yes** |
| | Also `GATEKEEPER_PRACTICE` or the service-role key | none | Practice data or a key that bypasses all rules | **never** |
| Repo visibility | Keep private until the #11 ship gate, then make it public | Vercel Hobby deploys private personal repos; going public is one decision with the README ready | Founders cannot see the code until #11 | **yes (his call)** |
| | Public now | Code visible at once | README still unfinished | no |
| If Supabase pauses (free tier, 7 days idle) | Leave it | The live site is static, so it keeps working; a failed rebuild leaves the last good deploy live | A new deploy needs a manual unpause first | **yes** |

## Steps

1. Claude: rewrite SETUP.md section 5 (Vercel) and mark section 4 (Render) as not needed (G16).
2. Shreyas: follow section 5 (import repo, root `web/`, two keys, Deploy), paste the live URL here.
3. Claude, in a sub-agent with agent-browser on the live URL: Home, Results, the replay index, 3 replays (one
   per featured kind), Report; at 360, 390 and 1280 px; no console errors, no horizontal scroll; numbers equal
   Supabase; report prints on one page. Also confirms no key appears in the shipped files.
4. Claude: tick #10's acceptance criteria, close it, update DECISIONS (G24), ARCHITECTURE, GLOSSARY (CDN,
   static export, preview deployment), PROGRESS.
