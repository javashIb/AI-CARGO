# YUKAI — AI freight marketplace for Uzbekistan

Uzbek trucks drive roughly 40% of their kilometres empty. A truck that delivers
into Tashkent returns to Bukhara with nothing aboard. YUKAI matches each load
to a truck **already heading that way**, turning the empty return leg into a
paid one.

Built for the President Tech Award.

---

## Run it

```bash
cp .env.example .env
make up          # postgres + redis + api + web
make migrate
make seed
```

| | |
|---|---|
| Web | http://localhost:3000 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

Demo accounts (OTP `000000` while `DEMO_MODE=true`):

| Role | Phone |
|---|---|
| Shipper | `+998901111111` |
| Carrier | `+998902222222` |
| Buyer | `+998903333333` |

The landing page's **Demoni ochish** button signs in as the shipper directly.

```bash
make test        # matching engine suite
make simulate    # move the fleet so /map is alive
```

---

## The matching engine

Three layers, deliberately not collapsed — the layering is the argument.

**Layer 1 · hard constraints, in PostGIS** — `candidate_vehicles()` filters on
capacity, volume, trailer type, ADR permit, temperature envelope, a
GIST-indexed radius and time feasibility. Thousands of vehicles become tens
before a row reaches Python.

**Layer 2 · weighted scoring, explainable** — six components summing to exactly
1.0. Every match stores its full breakdown and reason keys the UI renders as
chips. A match that cannot explain itself is treated as a bug, and the test
suite enforces it.

| Component | Weight |
|---|---|
| proximity | 0.28 |
| **backhaul** | **0.20** |
| price fit | 0.18 |
| reliability | 0.14 |
| capacity fit | 0.12 |
| cargo affinity | 0.08 |

**Layer 3 · global assignment** — the Hungarian algorithm over a `1 − score`
cost matrix. Greedy allocation strands loads it cannot place, so the comparison
is reported as deadhead **per placed load**, not as raw totals.

Empty kilometres saved is a counterfactual, computed per match:

```
road(vehicle → home) − (deadhead + road(dropoff → home))
```

floored at zero. Every figure on the impact dashboard traces back to that line.

---

## Layout

```
backend/app/matching/    the engine — geo, weights, filters, scoring, assignment
backend/app/seed/        deterministic demo dataset + fleet simulator
backend/tests/           73 tests; 58 pure, 15 against live PostGIS
frontend/app/            landing, auth, dashboard, loads, matches, map, trade, impact
frontend/components/     match cards, score breakdown, fleet map, WebGL hero
```

Stack is locked in [CLAUDE.md](CLAUDE.md) §2: FastAPI + SQLAlchemy 2.0 async +
PostGIS + Redis, Next.js 14 + Tailwind + MapLibre + Recharts, GSAP and three.js
on the landing page.

---

## Documentation

| | |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Product spec and the locked stack |
| [BUILD_PROMPTS.md](BUILD_PROMPTS.md) | The build plan this was written against |
| [DEPLOY.md](DEPLOY.md) | VPS deployment, rollback, troubleshooting |
| [DEMO.md](DEMO.md) | Five-minute run of show with fallbacks |
| [ANSWERS.md](ANSWERS.md) | Judge Q&A, including what is *not* real |

---

## Honesty notes

The dataset is a deterministic simulation, not production traffic. The
geography and corridors are real; the users, trucks and trips are generated
from a fixed seed. The **engine** is real — the same code path would run on
live data.

The score-vs-acceptance chart on `/impact` describes seeded history and is a
demonstration of the metric, not empirical validation. The API says so in its
own payload. See [ANSWERS.md](ANSWERS.md).
