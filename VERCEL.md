# VERCEL.md — deploying YUKAI to Vercel

Vercel runs both services from this repo: the Next.js frontend and the FastAPI
backend, behind one domain. Judges get a single `*.vercel.app` URL.

Vercel does not provide a database, so Postgres and Redis come from its
Marketplace. Budget ~20 minutes.

> **Read [What changes on Vercel](#what-changes-on-vercel) before the pitch.**
> Two features work differently here than on a VPS.

---

## 1. Database first — before you deploy

The backend is useless without PostGIS, so set this up first.

1. Vercel dashboard → **Storage** → **Create Database** → **Neon** (Postgres)
2. Region: pick the one closest to Uzbekistan — **Frankfurt (`eu-central-1`)**
3. Once created, open it → **Connect** → copy the **pooled** connection string
   (it contains `-pooler`). Use the pooled one: serverless opens and drops
   connections constantly and will exhaust a direct endpoint.

Neon ships PostGIS; migration `0001` enables the extension itself.

### Redis (optional)

**Storage** → **Create Database** → **Upstash** (Redis). Copy its `REDIS_URL`.

Skip it if you like — without Redis, match results are recomputed instead of
cached (~140 ms instead of ~2 ms) and nothing breaks. The app degrades rather
than fails.

---

## 2. Import the repo

Vercel → **Add New** → **Project** → import **`javashIb/AI-CARGO`**.

It detects both services from `vercel.json`. Leave **Root Directory** as `./` —
the config points each service at its own folder.

---

## 3. Environment variables

Set these on the project (**Settings → Environment Variables**), for all
environments:

| Name | Value |
|---|---|
| `DATABASE_URL` | Neon **pooled** connection string |
| `JWT_SECRET` | `openssl rand -hex 32` — never the dev default |
| `DEMO_MODE` | `true` |
| `REDIS_URL` | Upstash URL, or leave unset |

You do **not** need `NEXT_PUBLIC_API_URL`. The frontend calls its own origin and
`vercel.json` routes `/api/*` to the backend — same origin, no CORS, nothing to
rebuild if the domain changes.

`VERCEL=1` is set by the platform automatically; the backend reads it to switch
to serverless connection pooling.

---

## 4. Migrate and seed

Run these **from your laptop against the Neon database** — one-off jobs are
awkward on serverless and there is no reason to fight it.

```bash
cd ~/ai/yukai/backend
export PATH="$HOME/.local/bin:$PATH"

# The DIRECT connection string (no -pooler) — migrations create extensions
# and types, which a transaction pooler cannot do.
export DATABASE_URL='postgresql+asyncpg://USER:PASSWORD@ep-xxx.eu-central-1.aws.neon.tech/neondb'

uv run alembic upgrade head
uv run python -m app.seed.seed
```

The seed prints its own acceptance check — it fails loudly if any load has no
feasible vehicle, so you know the demo data is sound before you show anyone.

---

## 5. Deploy and verify

Push, or hit **Deploy**. Then check the API is actually alive — a frontend that
renders while the backend 500s looks fine until someone clicks something:

```bash
curl -s https://YOUR-APP.vercel.app/health
# {"status":"ok","demo_mode":true}

curl -s https://YOUR-APP.vercel.app/api/v1/analytics/public
# {"vehicles":90,"open_loads":121,...}
```

Then open the site and walk [DEMO.md](DEMO.md) end to end. Sign in with the
demo shipper (`+998901111111`) — the landing page's **Demoni ochish** does it in
one click.

---

## What changes on Vercel

Serverless has no long-running processes and no websocket server. Two things
therefore work differently. Both are handled, but know which is which.

**The live map.** On a VPS, `app.seed.simulate` moves the fleet and pushes
positions over `WS /api/v1/ws/fleet`. Neither exists here. Instead the map calls
`POST /api/v1/demo/advance` every three seconds, which steps every travelling
vehicle along its route in a single SQL statement, and refetches. Trucks still
move; the mechanism is polling rather than push. Nothing to start before going
on stage.

**Layer 3 uses an in-repo solver.** CLAUDE.md §2 specifies
`scipy.optimize.linear_sum_assignment`. scipy and numpy together are ~159 MB
against a 250 MB function budget — for one function call — so the same
Jonker-Volgenant algorithm lives in `app/matching/hungarian.py`, tested against
brute-force optima. The Docker path uses it too, so both runtimes run identical
code.

**Cold starts.** On the Hobby plan an idle function takes a second or two to
wake. Load the site once a minute before you present.

---

## If something is wrong

| Symptom | Cause | Fix |
|---|---|---|
| `/health` 500s | `DATABASE_URL` unset or not the pooled string | Check env vars; redeploy after changing them |
| `dialect "postgres" not found` | Provider gave a `postgres://` URL | Handled automatically — if it persists, use `postgresql+asyncpg://` explicitly |
| Every API call times out | Direct (non-pooled) Neon endpoint | Switch to the `-pooler` string |
| `relation "vehicles" does not exist` | Migrations never ran | Section 4, against the **direct** URL |
| Matching returns nothing | Seed not run, or pickup windows expired | Re-run the seed — windows are relative to seed time |
| Map static | Demo mode off | `DEMO_MODE=true`; `/demo/advance` refuses otherwise |
| Function exceeds size limit | scipy crept back into `requirements.txt` | It must not be there — see above |

**Re-seed the morning of the pitch.** Load pickup windows are relative to seed
time, so a stale seed shrinks the candidate pool and matching quietly returns
less.

---

## The alternative

If you would rather have one machine, everything on it, no marketplace
add-ons, and the websocket and simulator working as originally built —
[DEPLOY.md](DEPLOY.md) puts the whole stack on a single VPS with `./deploy.sh`.
Both paths give a working public URL.
