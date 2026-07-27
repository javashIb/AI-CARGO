# BUILD_PROMPTS.md — 3-Day Sprint for Claude Code

**How to use this file**

1. `mkdir yukai && cd yukai && git init`
2. Copy `CLAUDE.md` into the repo root. Claude Code reads it automatically.
3. Run `claude` in that folder.
4. Paste prompts **one at a time, in order**. Do not skip ahead, do not paste two at once.
5. After each phase, run the **VERIFY** command yourself. If it fails, paste the
   error back before moving on. A broken foundation compounds.

**Time boxes are hard.** If a phase runs over, tell Claude:
`"Time box exceeded. Cut scope to the minimum that satisfies the VERIFY step and move on."`

---

## Day 1 — Foundation, data, and the engine

| Block | Phase | Time |
|---|---|---|
| 09:00–10:00 | P0 Scaffold | 1 h |
| 10:00–12:00 | P1 Schema + migrations | 2 h |
| 12:00–13:30 | P2 Seed data | 1.5 h |
| 13:30–15:00 | P3 Auth | 1.5 h |
| 15:00–19:00 | **P4 Matching engine** ⭐ | 4 h |
| 19:00–20:00 | P5 Engine tests | 1 h |

---

### P0 — Scaffold (1 h)

```
Read CLAUDE.md fully.

Create the monorepo scaffold exactly as specified in §3.

Backend: FastAPI + SQLAlchemy 2.0 async + Alembic + pydantic-settings,
managed with uv, Python 3.11. App factory in app/main.py with CORS,
a /health endpoint, and a versioned /api/v1 router mount point.
app/db.py exposes an async engine and a get_session FastAPI dependency.
app/config.py loads DATABASE_URL, REDIS_URL, JWT_SECRET, DEMO_MODE from env.

Frontend: Next.js 14 App Router, TypeScript strict, Tailwind, shadcn/ui
initialized with the dark zinc theme from §9. lib/api.ts is a typed fetch
wrapper reading NEXT_PUBLIC_API_URL.

Root: docker-compose.yml with four services — postgres (postgis/postgis:16-3.4,
named volume, healthcheck), redis:7-alpine, api (hot reload, depends on healthy
postgres), web. Plus .env.example and a Makefile with: up, down, migrate,
seed, logs, psql.

Do not write any business logic. Stop when `docker compose up` brings all four
services up healthy.
```

**VERIFY:** `docker compose up -d && curl localhost:8000/health` → `{"status":"ok"}`,
and `localhost:3000` renders a dark page.

---

### P1 — Schema + migrations (2 h)

```
Implement the database schema from CLAUDE.md §5 exactly. Do not add, rename,
or drop columns.

1. Alembic migration 0001_initial: enables the postgis and pgcrypto extensions,
   creates all enums, all tables, all indexes, and the candidate_vehicles()
   function from §6 Layer 1, in dependency order. Write a working downgrade().

2. SQLAlchemy 2.0 models under app/models/, one file per domain as laid out in
   §3, using DeclarativeBase with Mapped[] / mapped_column() typed style and
   GeoAlchemy2 Geography(geometry_type="POINT", srid=4326) for geo columns.
   Use native Postgres enums via sa.Enum(..., name="..."), ARRAY for the
   array columns, and JSONB for score_breakdown. Wire relationships with
   back_populates and lazy="raise" to prevent accidental N+1.

3. app/models/base.py holds the DeclarativeBase plus UUIDMixin and
   TimestampMixin.

Types must match the DDL precisely — BIGINT for UZS, NUMERIC for km and
scores. Never use Float for money.
```

**VERIFY:** `make migrate` succeeds, then
`docker compose exec postgres psql -U yukai -d yukai -c "\dt"` lists 14 tables and
`\df candidate_vehicles` shows the function.

---

### P2 — Seed data (1.5 h)

```
Build the demo dataset per CLAUDE.md §8.

app/seed/geo_uz.py: the CITIES dict and CORRIDORS list exactly as given, plus
helpers — haversine_km(a,b), road_km(a,b) = haversine * 1.32, and
jitter(point, radius_km) for scattering entities realistically around a city.

app/seed/seed.py: idempotent (truncate-then-insert), random.Random(42),
runnable as `python -m app.seed.seed`. Generate:
  - 60 carriers, 40 shippers, 15 buyers, 12 sellers — realistic Uzbek names and
    +998 phone numbers, ratings skewed high (mean 4.4), completed_trips varied
  - 90 vehicles across all vehicle_types, capacities 3t–40t, positioned along
    the CORRIDORS not just in city centers, home_base distributed across regions
  - CRITICAL: ~25 vehicles with status='RETURNING_EMPTY' positioned mid-corridor
    heading back toward home_base. These are the backhaul demo cases — the seed
    must contain the problem the product solves.
  - 120 open cargo_loads with realistic Uzbek freight (cotton, fruit, textiles,
    cement, fertilizer, auto parts, refrigerated dairy), budgets computed as
    route_km * 3000–4200 UZS with noise, pickup windows spread over 7 days
  - 40 trade_listings and 25 trade_requests with overlapping categories and
    cities so trade matching returns real results
  - 200 historical trips in DELIVERED status with trip_events, ratings, and
    populated empty_km_saved / co2_saved_kg so the analytics page has a curve

Print a summary table of row counts when done.
```

**VERIFY:** `make seed` prints counts; querying `candidate_vehicles()` with any
seeded load id returns **more than 5 rows**. If it returns 0, the seed geography
is wrong — fix before continuing.

---

### P3 — Auth (1.5 h)

```
Implement phone-OTP auth per CLAUDE.md §7.

POST /auth/otp/request — normalizes the phone to E.164 (+998...), generates a
6-digit code, stores only its bcrypt hash in otp_codes with a 5-minute expiry,
rate-limited to 3 requests per phone per 10 minutes via Redis. When
DEMO_MODE=true the code is always 000000 and is returned in the response body;
otherwise it is logged, not returned. Do not integrate a real SMS provider.

POST /auth/otp/verify — validates code, max 5 attempts, marks consumed,
creates the user on first login, returns access (15 min) + refresh (30 d) JWTs.
POST /auth/refresh with rotation. GET /me returns the current user.

app/api/deps.py: get_current_user (decodes JWT, loads user) and a
require_roles(*roles) dependency factory for RBAC. Users are multi-role —
check membership in the roles array, never equality.

Frontend: /login with a two-step phone → OTP form, shadcn InputOTP, tokens in
memory + refresh in an httpOnly cookie, a TanStack Query auth provider, and
middleware protecting the (app) route group. In DEMO_MODE prefill the OTP field.
```

**VERIFY:** log in end-to-end as `+998901111111` with code `000000` and land on
a protected dashboard.

---

### P4 — ⭐ Matching engine (4 h) — the most important prompt in this file

```
Implement the AI Matching Engine exactly as specified in CLAUDE.md §6. This is
the core IP of the product; treat it as the highest-quality code in the repo.
Full type hints, docstrings explaining the reasoning, no magic numbers outside
weights.py.

app/matching/geo.py
  haversine_km, road_km (×1.32), bearing_deg, angular_diff, and
  corridor_alignment(vehicle_pos, home_base, pickup, dropoff) -> float in [0,1]
  measuring how well a load's direction aligns with the vehicle's homeward
  direction. Pure functions, no DB, fully unit-testable.

app/matching/weights.py
  MatchWeights frozen dataclass with the exact defaults from §6, a validate()
  asserting the weights sum to 1.0, and a stable weights_hash() for cache keys.

app/matching/filters.py
  fetch_candidates(session, load_id, radius_km) calling the candidate_vehicles()
  SQL function and returning typed Candidate dataclasses. Progressive radius
  widening: try 150 km, then 300, then 600, stopping as soon as >= 15
  candidates are found. Never load the full vehicle table into Python.

app/matching/scoring.py
  One pure function per component, each returning (normalized_score, raw_value):
  score_proximity, score_backhaul, score_price_fit, score_reliability,
  score_capacity_fit, score_cargo_affinity — formulas exactly as tabulated in §6.
  Then score_candidate(...) -> ScoredMatch carrying total_score, the full
  score_breakdown dict ({component: {raw, norm, weight, contribution}}), and an
  explanation list of reason keys.

  Reason keys to emit when their condition holds:
  BACKHAUL_ELIMINATES_{km}KM, ALREADY_RETURNING_EMPTY, NEARBY_{km}KM,
  WITHIN_BUDGET, UNDER_BUDGET_BY_{pct}, TOP_RATED_CARRIER,
  {pct}_PERCENT_UTILIZATION, EXPERIENCED_WITH_{cargo_type}, ARRIVES_{h}H_EARLY.
  Explainability is a hard requirement — a match with an empty explanation list
  is a bug.

  Cargo affinity needs one aggregate query over historical delivered trips
  grouped by carrier and cargo type. Fetch it once per matching run and pass it
  in — do not query per candidate.

app/matching/assignment.py
  optimize_fleet(loads, vehicles, scores) building a cost matrix
  C[i][j] = 1 - score, infeasible pairs set to 1e6, solved with
  scipy.optimize.linear_sum_assignment. Return FleetAssignment with the pairs,
  total_empty_km_greedy, total_empty_km_optimized, and improvement_pct.

app/matching/engine.py
  async match_load(session, load_id, top_n=10, weights=DEFAULT) -> list[MatchResult]
    filter -> score -> sort -> take top_n -> persist to the matches table with
    rank, breakdown, explanation, deadhead_km, empty_km_saved, suggested price,
    and ETAs. Upsert on (load_id, vehicle_id). Cache in Redis under
    match:{load_id}:{weights_hash} for 120s.
  async match_fleet(session, load_ids) -> FleetAssignment
  async match_trade(session, request_id) -> list[TradeMatchResult]
    category and quantity match, then geospatial proximity of listing to the
    buyer's delivery location, then the cheapest feasible vehicle for that
    lane — returning goods_cost, logistics_cost, and total_landed_cost as one
    bundled quote. This is the platform's differentiator.

Endpoints: POST /loads/{id}/match, GET /loads/{id}/matches,
POST /trade/requests/{id}/match, POST /analytics/optimizer.

Performance target: match_load under 400 ms against the seeded dataset.
Log the elapsed time of each stage at INFO.
```

**VERIFY:**
`curl -X POST localhost:8000/api/v1/loads/{seeded_load_id}/match` returns 10
ranked matches, each with a non-empty `explanation` array and a
`score_breakdown` whose contributions sum to `total_score`. At least one match
must have `is_backhaul: true`. Latency under 400 ms.

---

### P5 — Engine tests (1 h)

```
Write backend/tests/test_matching.py with pytest + pytest-asyncio. This is the
only test file required, because the engine is the claim we are making on stage.

Cover:
  - each scoring component in isolation: boundary values, monotonicity
    (closer is never worse), and output always within [0,1]
  - weights sum to exactly 1.0
  - hard filters genuinely exclude: overweight cargo, wrong vehicle type,
    missing ADR permit, out-of-temperature-range reefer cargo, and a vehicle
    that cannot physically reach the pickup before the window closes
  - a truck returning empty toward the load's destination outranks an
    equidistant idle truck (the core backhaul thesis)
  - linear_sum_assignment never double-books a vehicle across loads
  - optimize_fleet's improvement_pct is greater than 0 on the seeded data
  - determinism: identical inputs produce identical rankings

Use a transactional fixture that rolls back. Target ~90% coverage of
app/matching/. Add `make test`.
```

**VERIFY:** `make test` — all green. **Screenshot this.** A passing test suite
over your AI core is a credibility slide.

---

## Day 2 — Product surface

| Block | Phase | Time |
|---|---|---|
| 09:00–11:00 | P6 Core API | 2 h |
| 11:00–13:00 | P7 App shell + load posting | 2 h |
| 13:00–16:00 | **P8 Match results screen** ⭐ | 3 h |
| 16:00–18:00 | P9 Live fleet map | 2 h |
| 18:00–20:00 | P10 Trade layer | 2 h |

---

### P6 — Core API (2 h)

```
Implement the remaining endpoints in CLAUDE.md §7: loads CRUD (auto-computing
route_km with road_km on create), vehicles CRUD plus PATCH position (writes to
vehicle_positions and updates the denormalized current_location, publishing to
a Redis pubsub channel), /vehicles/nearby using ST_DWithin, bids with
counter-offer chains, POST /bids/{id}/accept as an atomic transaction that
creates a trip, flips the load to MATCHED, sets the vehicle EN_ROUTE, and
rejects all sibling bids; trip event transitions with a validated state machine;
and GET /analytics/impact aggregating empty_km_saved, co2_saved_kg (use
2.68 kg CO₂ per litre diesel), total ton-km, average seconds from load post to
first match, and match acceptance rate — plus a 30-day daily series for charts.

Pydantic v2 schemas throughout, with a GeoPoint {lat, lng} model that serializes
to and from PostGIS. Cursor pagination. The error envelope from §7. RBAC on
every mutating endpoint. Full OpenAPI docs with examples.
```

**VERIFY:** `/docs` renders every endpoint; post a load → match → bid → accept
→ trip, entirely through Swagger.

---

### P7 — App shell + load posting (2 h)

```
Build the authenticated app shell and the load-posting flow.

Shell: sidebar navigation (Dashboard, Loads, Map, Trade, Impact), a role
switcher visible in DEMO_MODE for instant persona changes on stage, a UZ/RU/EN
toggle backed by a flat JSON dictionary in lib/i18n.ts, and the dark
control-room theme from §9.

Dashboard: role-aware KPI cards with animated count-up numbers — shippers see
active loads, matches waiting, sum saved; carriers see nearby loads, current
empty km, earnings this month.

POST /loads form: a two-column layout with a MapLibre picker for pickup and
dropoff (searchable city dropdown seeded from CITIES, draggable pins), cargo
type, weight, volume, vehicle type multiselect, ADR toggle, temperature range
shown only for PERISHABLE cargo, date-time windows, and a budget range slider
that displays a live suggested price computed as route_km × 3500 UZS. Live
route preview line and distance readout as soon as both points are set.
react-hook-form + zod. Format money as `12 400 000 so'm`.

Loads list: filterable table with status pills, route with an origin→destination
arrow, weight, budget, and a match count badge.
```

**VERIFY:** post a load through the UI and see it appear in the list with a
correct `route_km`.

---

### P8 — ⭐ Match results screen (3 h) — the screenshot that goes in the deck

```
Build /matches/[loadId]. This is the single most important screen in the
product. Budget the full 3 hours; it is what judges photograph.

Layout: split view. Left is a ranked, scrollable list of MatchCards. Right is a
sticky MapLibre map.

MatchCard (per §9):
  - rank badge, carrier name, rating stars, vehicle type icon and plate
  - a large total score rendered as an animated horizontal bar, emerald fill
  - ScoreBreakdown: six stacked mini-bars, one per component, each showing the
    weighted contribution, with a hover popover revealing the raw value
    ("Proximity — truck is 42 km from pickup")
  - reason chips rendered from the explanation keys, translated into human
    sentences via i18n. BACKHAUL chips get a distinct emerald glow.
  - deadhead km, ETA, suggested price, and a Request / Bid action
  - if is_backhaul, a highlighted ribbon: "Saves 240 empty km"

Map behaviour — this is the wow moment:
  - the load's route drawn as a solid sky-400 line
  - the hovered match's vehicle position pinned, with a dashed red line from
    vehicle to pickup representing deadhead
  - on selecting a backhaul match, animate the dashed red deadhead line
    collapsing into the solid green matched route, with the counter above the
    map ticking down the empty kilometers
  - all other candidate vehicles as dim ghost markers

Header: "AI analyzed 87 vehicles in 340 ms" with the real candidate count and
real latency from the API response. Do not fake these numbers.

A "Find AI Matches" button on the load detail page triggers the run with a
2-second staged progress animation (Filtering → Scoring → Optimizing) so the
AI work is legible rather than instant and invisible.
```

**VERIFY:** open a seeded load, run matching, and confirm a backhaul match
renders with its ribbon and the map animation plays smoothly. Test on a phone
viewport.

---

### P9 — Live fleet map (2 h)

```
Build /map — the operations view.

MapLibre full-bleed, centered on Uzbekistan, dark basemap (CARTO dark-matter or
OpenFreeMap Liberty — no API key). Render all vehicles as markers colored by
status: emerald AVAILABLE, sky EN_ROUTE, amber RETURNING_EMPTY, zinc OFFLINE.
Active trips draw their route line with an animated dashed flow. Cluster
markers above 50 in view. Clicking a vehicle opens a side panel with its
details, current trip, and recent trip_events timeline.

Realtime: WS /api/v1/ws/fleet pushes position updates from Redis pubsub;
markers interpolate smoothly to new positions rather than jumping.

Add a backend demo simulator — `python -m app.seed.simulate` — that advances
every EN_ROUTE vehicle along its route every 2 seconds, publishing positions.
The map must look alive during the pitch. Make it a Makefile target and a
docker-compose profile so it can be started before going on stage.

Add a heatmap toggle showing where empty trucks cluster. That visual alone
argues the market problem.
```

**VERIFY:** run the simulator and watch trucks move in real time across two
browser windows simultaneously.

---

### P10 — Trade layer (2 h)

```
Build the buyer↔seller commerce layer — the feature that separates this from
every Uber-for-trucks clone.

/trade/listings: seller-facing grid with create form (category, quantity, unit,
unit price, location, availability window).
/trade/requests: buyer-facing form for what they need and where.
/trade/requests/[id]/matches: for a buyer request, render bundled quote cards —
each showing the seller, distance, goods cost, logistics cost, and total landed
cost, with a clear breakdown bar splitting goods vs transport. Include the
suggested vehicle and its backhaul status.

The headline on this page: "One quote. Goods and delivery, matched together."
Add a comparison strip showing the naive alternative — nearest seller without
transport optimization — and the sum saved by bundling.

Accepting a bundled quote creates the cargo_load, runs match_load, and creates
the trip in one transaction.
```

**VERIFY:** a buyer request returns at least 3 bundled quotes with correct
landed-cost arithmetic.

---

## Day 3 — Proof, polish, and ship

| Block | Phase | Time |
|---|---|---|
| 09:00–11:00 | **P11 Impact dashboard** ⭐ | 2 h |
| 11:00–12:30 | P12 Landing page | 1.5 h |
| 12:30–14:30 | P13 Deploy | 2 h |
| 14:30–16:30 | P14 Hardening | 2 h |
| 16:30–18:00 | P15 Demo rehearsal | 1.5 h |
| 18:00–20:00 | Buffer — protect this | 2 h |

---

### P11 — ⭐ Impact dashboard (2 h)

```
Build /impact — the ROI page. This is where the pitch is won.

Hero row, animated count-up: empty kilometers eliminated, CO₂ avoided (kg),
sum returned to carriers, total ton-km moved, average time to first match
(seconds), match acceptance rate. Every number sourced from
/analytics/impact — nothing hardcoded.

Charts (Recharts, dark theme):
  - 30-day area chart: empty km with the platform vs the counterfactual without
  - bar chart of the top freight corridors by volume
  - donut of vehicle utilization
  - scatter of match score vs acceptance rate, arguing the engine's scores
    genuinely predict real-world acceptance

The Fleet Optimizer panel: a button that runs match_fleet across all open loads
and renders a live before/after comparison — greedy total empty km vs optimized
total, with the percentage improvement in large emerald type and a bar race
animation between the two. Show the elapsed solve time and the number of
load-vehicle pairs evaluated.

Add a methodology footnote explaining how empty km and CO₂ are calculated
(2.68 kg CO₂/L diesel × fuel_l_per_100km). Judges will ask; having the answer
on screen is a credibility multiplier.
```

**VERIFY:** every figure traces to a real query. Be ready to explain any of
them under questioning.

---

### P12 — Landing page (1.5 h)

```
Build the public landing page at /. Judges open this first.

Hero: "Uzbekistan's trucks drive 40% of their kilometers empty." Subhead
introducing the AI matching engine. Two CTAs: Enter Demo (one click into a
seeded shipper session, no signup) and Watch Match (scrolls to a live embedded
matching animation).

Sections: the problem with a live counter of empty km detected right now in the
platform; how it works in three steps; the AI engine explained with the
three-layer diagram from §6, in plain language; live platform stats pulled from
/analytics/impact; the trade+transport bundling differentiator; and a footer.

Fully responsive, UZ/RU/EN, sub-2-second load. Add OG meta tags and a favicon —
the link will be shared among judges.
```

---

### P13 — Deploy (2 h)

```
Deploy to production on a single VPS.

Multi-stage Dockerfiles: backend on python:3.11-slim with uv and a non-root
user; frontend as a Next.js standalone build. docker-compose.prod.yml adding
Caddy as a reverse proxy with automatic TLS, service restart policies, health
checks, and a Postgres backup volume. Environment via .env.prod, secrets never
committed.

Add a deploy.sh that builds, migrates, seeds, and restarts. A GitHub Action
running lint + tests on push. Structured JSON logging and Sentry-compatible
error capture if a DSN is present.

Then produce DEPLOY.md with exact VPS commands, DNS setup, and a rollback
procedure.
```

**VERIFY:** the live HTTPS URL works from a phone on mobile data — not just
your laptop on wifi.

---

### P14 — Hardening (2 h)

```
Demo-proof the application. Assume the venue wifi is bad and a judge will click
something unexpected.

1. Every list and card has a skeleton loading state — never a spinner, never a
   blank screen.
2. Every empty state has a helpful illustration and a CTA. During the demo no
   empty state should ever appear; if one can, seed around it.
3. Error boundaries on every route with a friendly retry, never a stack trace.
4. TanStack Query: staleTime 30s, retry twice with backoff, and prefetch the
   match results for the demo load so the reveal is instant.
5. Add a DEMO_MODE reset endpoint and a hidden keyboard shortcut (Ctrl+Shift+R)
   that re-seeds and returns to a clean state in under 5 seconds. You will need
   this between judging sessions.
6. Test the full demo script from §10 on: laptop Chrome, iPhone Safari, and
   Android Chrome. Fix anything that breaks.
7. Lighthouse: performance above 85, accessibility above 90.
8. Add a service worker caching the app shell so a wifi drop mid-demo does not
   produce a white screen.

Report anything you could not fix rather than papering over it.
```

---

### P15 — Demo rehearsal (1.5 h)

```
Produce the pitch materials and validate the run of show.

1. DEMO.md — the §10 script with exact click paths, the URL for each step, the
   spoken line for each screen, timings summing to 5 minutes, and a fallback
   action for each step if something fails live.
2. Verify every step end to end three times against the production URL, timing
   each run. If any run exceeds 5:30, cut a step.
3. Capture screenshots of: the match results screen with a backhaul highlighted,
   the live fleet map, the impact dashboard, and the passing test suite. Save
   them to /docs/screenshots for the deck.
4. Record a 90-second screen capture of the happy path as an offline backup in
   case the venue network fails entirely. This is not optional.
5. Write ANSWERS.md preparing responses to the questions judges will ask:
   How does the AI actually work? What is your data moat? How does this scale
   past 10,000 trucks? What is the business model and unit economics? What is
   the regulatory position on freight brokerage in Uzbekistan? Why will
   incumbents not simply copy this?
```

---

## Emergency protocol

If you fall behind, cut in this order — the list is ordered by what judges will
least miss:

1. Trade layer (P10) — cut to a static mockup screen
2. Live map realtime (P9) — cut the simulator, use static positions
3. Landing page (P12) — cut to hero plus CTA only
4. Fleet optimizer panel (P11) — cut to a static before/after figure

**Never cut:** the matching engine (P4), its tests (P5), the match results
screen (P8), the impact numbers (P11 hero row), or deployment (P13). Those five
are the entire argument.

## Prompts to keep handy

- `"Show me the current state of the plan and what's next."`
- `"Time box exceeded. Cut scope to the minimum that satisfies VERIFY and move on."`
- `"This broke: <paste error>. Fix the root cause, don't work around it."`
- `"Re-read CLAUDE.md §6 and confirm the implementation matches it exactly."`
- `"I'm demoing in 2 hours. What's the highest-risk thing still unfinished?"`
