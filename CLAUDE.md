# CLAUDE.md — YUKAI (Yuk + AI) Cargo & Logistics Platform

> This file is the single source of truth for the project. Read it fully before
> writing any code. Do not invent alternative stacks, schemas, or naming.
> If something here conflicts with a user instruction, ask before deviating.

---

## 1. Mission & constraints

**Product:** A four-sided AI freight marketplace for Uzbekistan. Cargo owners
(shippers) post loads, carriers (truck owners/drivers) haul them, and a
buyer↔seller commerce layer sits on top so a trade and its transport are
matched together in one quote.

**Purpose of this build:** Submission to the **President Tech Award**
(Uzbekistan). This is a *demo-first* build.

**HARD CONSTRAINT: 3 calendar days to a working, deployed demo.**

This constraint outranks everything else. Decision rule for any tradeoff:

> Does this appear in the 5-minute stage demo?
> **No** → do not build it. Stub it, seed it, or delete it.
> **Yes** → build it well enough that it cannot fail live.

**The one number that wins:** *empty kilometers eliminated*. Uzbek trucks
routinely return empty from Tashkent to Samarkand / Bukhara / Nukus. Every
screen should ladder up to "we cut deadhead by X% and put Y sum back in the
driver's pocket." Build toward that claim.

### Explicit cut list (DO NOT BUILD)
- Self-hosted OSRM / real road routing → use haversine × 1.32 road factor
- Real SMS OTP gateway (Eskiz/Play Mobile) → OTP UI is real, code is `000000` in demo mode
- Payments, escrow, invoicing, e-signature
- React Native app → responsive PWA only
- Kubernetes, microservices, message queues, event sourcing
- Admin CMS, password reset flows, email
- Unit test suites beyond the matching engine (that one IS tested — it's the claim)
- i18n beyond a UZ/RU/EN toggle over a flat JSON dictionary

---

## 2. Stack (locked — do not substitute)

| Layer | Choice |
|---|---|
| Backend | FastAPI (Python 3.11), Pydantic v2, SQLAlchemy 2.0 (typed, async) |
| DB | PostgreSQL 16 + **PostGIS 3.4** |
| Cache / realtime | Redis 7 |
| Migrations | Alembic |
| Optimization | `scipy.optimize.linear_sum_assignment`, `numpy`; OR-Tools only if time allows |
| Frontend | Next.js 14 App Router, TypeScript strict, Tailwind, shadcn/ui |
| Maps | MapLibre GL JS + free CARTO/OpenFreeMap raster style (no API key) |
| Charts | Recharts |
| State/data | TanStack Query + Zustand |
| Auth | JWT access (15m) + refresh (30d), phone-based identity |
| Deploy | Docker Compose on a single VPS, Caddy for TLS |

**Language rule:** all backend business logic in Python. No Node backend.
All geospatial filtering in **SQL/PostGIS**, never in Python loops.

---

## 3. Repository layout

```
yukai/
├── docker-compose.yml
├── .env.example
├── CLAUDE.md
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── alembic/
│   └── app/
│       ├── main.py                 # FastAPI app factory, CORS, routers
│       ├── config.py               # pydantic-settings
│       ├── db.py                   # async engine, session dependency
│       ├── models/                 # SQLAlchemy models, one file per domain
│       │   ├── base.py  user.py  vehicle.py  cargo.py
│       │   ├── matching.py  trip.py  trade.py
│       ├── schemas/                # Pydantic request/response DTOs
│       ├── api/v1/                 # routers: auth, loads, vehicles, matches,
│       │                           #          bids, trips, trade, analytics, ws
│       ├── services/
│       │   ├── auth.py  loads.py  trips.py  analytics.py
│       ├── matching/               # ⭐ THE CROWN JEWEL — see §6
│       │   ├── filters.py          # Layer 1 hard constraints (SQL)
│       │   ├── scoring.py          # Layer 2 weighted score + explainability
│       │   ├── assignment.py       # Layer 3 global optimization
│       │   ├── weights.py          # tunable MatchWeights dataclass
│       │   ├── geo.py              # haversine, road factor, bearing, corridor
│       │   └── engine.py           # public API: match_load(), match_fleet()
│       ├── seed/
│       │   ├── geo_uz.py           # real Uzbek cities + corridors
│       │   └── seed.py             # idempotent demo dataset generator
│       └── tests/test_matching.py  # the ONLY required test file
└── frontend/
    ├── Dockerfile
    ├── app/
    │   ├── (marketing)/page.tsx        # landing / pitch hero
    │   ├── (app)/dashboard/page.tsx    # role-aware home
    │   ├── (app)/loads/                # post + list + detail
    │   ├── (app)/matches/[loadId]/     # ⭐ AI match results — the money screen
    │   ├── (app)/map/page.tsx          # live fleet map
    │   ├── (app)/trade/                # buyer/seller listings
    │   └── (app)/impact/page.tsx       # ⭐ analytics: empty-km saved, CO₂
    ├── components/
    │   ├── map/FleetMap.tsx  RouteLayer.tsx
    │   ├── match/MatchCard.tsx  ScoreBreakdown.tsx  ExplainPopover.tsx
    │   └── ui/                          # shadcn
    └── lib/api.ts  lib/i18n.ts  lib/format.ts   # UZS + km formatting
```

---

## 4. Domain vocabulary (use these exact names everywhere)

| Term | Meaning |
|---|---|
| **shipper** | cargo owner posting a load |
| **carrier** | truck owner / driver taking loads |
| **load** | a shipment to be moved (`cargo_loads`) |
| **match** | an AI-scored (load, vehicle) pair |
| **bid** | carrier's price offer on a load |
| **trip** | an accepted match in execution |
| **deadhead / empty km** | distance driven with no cargo |
| **backhaul** | a return-leg load that eliminates deadhead |
| **corridor** | a major intercity freight route |

Currency is **UZS** (Uzbek sum), stored as `BIGINT` (whole sum, never float).
Distances stored in **km** as `NUMERIC(8,2)`. Weight in **kg**. Volume in **m³**.
All timestamps `TIMESTAMPTZ`, stored UTC, displayed Asia/Tashkent (UTC+5).
All geometry is `geography(Point, 4326)` — meters, not degrees.

---

## 5. Database schema (authoritative)

Create as `backend/alembic/versions/0001_initial.py` and mirror exactly in
SQLAlchemy models. `CREATE EXTENSION IF NOT EXISTS postgis;` runs first.

```sql
-- ============ ENUMS ============
CREATE TYPE user_role      AS ENUM ('SHIPPER','CARRIER','BUYER','SELLER','ADMIN');
CREATE TYPE vehicle_type   AS ENUM ('TENT','REEFER','FLATBED','TANKER','CONTAINER','DUMP','BOX','LOWBOY');
CREATE TYPE vehicle_status AS ENUM ('AVAILABLE','EN_ROUTE','RETURNING_EMPTY','MAINTENANCE','OFFLINE');
CREATE TYPE cargo_type     AS ENUM ('GENERAL','PERISHABLE','FRAGILE','HAZARDOUS','BULK','LIQUID','OVERSIZED','LIVESTOCK');
CREATE TYPE load_status    AS ENUM ('DRAFT','OPEN','MATCHED','IN_TRANSIT','DELIVERED','CANCELLED','EXPIRED');
CREATE TYPE match_status   AS ENUM ('SUGGESTED','VIEWED','BID_PLACED','ACCEPTED','REJECTED','EXPIRED');
CREATE TYPE bid_status     AS ENUM ('PENDING','ACCEPTED','REJECTED','WITHDRAWN','COUNTERED');
CREATE TYPE trip_status    AS ENUM ('ASSIGNED','AT_PICKUP','LOADED','IN_TRANSIT','AT_DROPOFF','DELIVERED','CANCELLED');
CREATE TYPE listing_status AS ENUM ('ACTIVE','RESERVED','SOLD','EXPIRED');

-- ============ IDENTITY ============
CREATE TABLE users (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phone           VARCHAR(20) UNIQUE NOT NULL,        -- E.164, e.g. +998901234567
  full_name       VARCHAR(160) NOT NULL,
  company_name    VARCHAR(160),
  tax_id          VARCHAR(32),                        -- INN/STIR
  password_hash   TEXT,
  roles           user_role[] NOT NULL DEFAULT '{SHIPPER}',  -- multi-role by design
  locale          CHAR(2) NOT NULL DEFAULT 'uz',
  rating          NUMERIC(3,2) NOT NULL DEFAULT 5.00,
  rating_count    INT NOT NULL DEFAULT 0,
  completed_trips INT NOT NULL DEFAULT 0,
  is_verified     BOOLEAN NOT NULL DEFAULT FALSE,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  home_location   geography(Point,4326),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_users_roles ON users USING GIN (roles);

CREATE TABLE otp_codes (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phone      VARCHAR(20) NOT NULL,
  code_hash  TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  consumed   BOOLEAN NOT NULL DEFAULT FALSE,
  attempts   SMALLINT NOT NULL DEFAULT 0
);
CREATE INDEX idx_otp_phone ON otp_codes (phone, expires_at DESC);

-- ============ SUPPLY: VEHICLES ============
CREATE TABLE vehicles (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  carrier_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plate_number      VARCHAR(20) UNIQUE NOT NULL,
  make_model        VARCHAR(120),
  v_type            vehicle_type NOT NULL,
  capacity_kg       INT NOT NULL CHECK (capacity_kg > 0),
  volume_m3         NUMERIC(7,2) NOT NULL CHECK (volume_m3 > 0),
  length_m          NUMERIC(5,2), width_m NUMERIC(5,2), height_m NUMERIC(5,2),
  has_adr           BOOLEAN NOT NULL DEFAULT FALSE,     -- hazardous permit
  adr_classes       TEXT[] DEFAULT '{}',
  has_gps           BOOLEAN NOT NULL DEFAULT TRUE,
  has_tail_lift     BOOLEAN NOT NULL DEFAULT FALSE,
  temp_min_c        SMALLINT, temp_max_c SMALLINT,      -- reefer range
  status            vehicle_status NOT NULL DEFAULT 'AVAILABLE',
  current_location  geography(Point,4326),
  location_updated_at TIMESTAMPTZ,
  home_base         geography(Point,4326) NOT NULL,     -- drives backhaul bonus
  available_from    TIMESTAMPTZ NOT NULL DEFAULT now(),
  cost_per_km_uzs   BIGINT NOT NULL DEFAULT 3200,
  fuel_l_per_100km  NUMERIC(5,2) NOT NULL DEFAULT 32.0, -- for CO2 math
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_veh_loc      ON vehicles USING GIST (current_location);
CREATE INDEX idx_veh_home     ON vehicles USING GIST (home_base);
CREATE INDEX idx_veh_avail    ON vehicles (status, v_type, capacity_kg);

-- ============ DEMAND: LOADS ============
CREATE TABLE cargo_loads (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  shipper_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title             VARCHAR(200) NOT NULL,
  description       TEXT,
  c_type            cargo_type NOT NULL DEFAULT 'GENERAL',
  weight_kg         INT NOT NULL CHECK (weight_kg > 0),
  volume_m3         NUMERIC(7,2) NOT NULL CHECK (volume_m3 > 0),
  allowed_v_types   vehicle_type[] NOT NULL DEFAULT '{}',  -- empty = any
  requires_adr      BOOLEAN NOT NULL DEFAULT FALSE,
  adr_class         VARCHAR(8),
  temp_min_c        SMALLINT, temp_max_c SMALLINT,
  pickup_location   geography(Point,4326) NOT NULL,
  pickup_address    VARCHAR(300) NOT NULL,
  pickup_city       VARCHAR(80) NOT NULL,
  dropoff_location  geography(Point,4326) NOT NULL,
  dropoff_address   VARCHAR(300) NOT NULL,
  dropoff_city      VARCHAR(80) NOT NULL,
  route_km          NUMERIC(8,2) NOT NULL,               -- cached at insert
  pickup_from       TIMESTAMPTZ NOT NULL,
  pickup_until      TIMESTAMPTZ NOT NULL,
  deliver_by        TIMESTAMPTZ NOT NULL,
  budget_min_uzs    BIGINT NOT NULL,
  budget_max_uzs    BIGINT NOT NULL CHECK (budget_max_uzs >= budget_min_uzs),
  status            load_status NOT NULL DEFAULT 'OPEN',
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (pickup_until >= pickup_from AND deliver_by >= pickup_until)
);
CREATE INDEX idx_load_pickup  ON cargo_loads USING GIST (pickup_location);
CREATE INDEX idx_load_dropoff ON cargo_loads USING GIST (dropoff_location);
CREATE INDEX idx_load_open    ON cargo_loads (status, pickup_from) WHERE status = 'OPEN';

-- ============ THE AI OUTPUT ============
CREATE TABLE matches (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  load_id            UUID NOT NULL REFERENCES cargo_loads(id) ON DELETE CASCADE,
  vehicle_id         UUID NOT NULL REFERENCES vehicles(id)    ON DELETE CASCADE,
  carrier_id         UUID NOT NULL REFERENCES users(id)       ON DELETE CASCADE,
  rank               SMALLINT NOT NULL,
  total_score        NUMERIC(5,4) NOT NULL,          -- 0.0000 – 1.0000
  score_breakdown    JSONB NOT NULL,                 -- {component: {raw, norm, weight, contribution}}
  explanation        TEXT[] NOT NULL DEFAULT '{}',   -- human-readable reasons (UZ/RU/EN keys)
  deadhead_km        NUMERIC(8,2) NOT NULL,          -- vehicle → pickup
  total_km           NUMERIC(8,2) NOT NULL,
  is_backhaul        BOOLEAN NOT NULL DEFAULT FALSE,
  empty_km_saved     NUMERIC(8,2) NOT NULL DEFAULT 0,
  suggested_price_uzs BIGINT NOT NULL,
  eta_pickup         TIMESTAMPTZ,
  eta_delivery       TIMESTAMPTZ,
  status             match_status NOT NULL DEFAULT 'SUGGESTED',
  engine_version     VARCHAR(16) NOT NULL DEFAULT 'v1',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at         TIMESTAMPTZ NOT NULL DEFAULT now() + interval '2 hours',
  UNIQUE (load_id, vehicle_id)
);
CREATE INDEX idx_match_load ON matches (load_id, rank);
CREATE INDEX idx_match_carrier ON matches (carrier_id, status, created_at DESC);

CREATE TABLE bids (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  load_id       UUID NOT NULL REFERENCES cargo_loads(id) ON DELETE CASCADE,
  carrier_id    UUID NOT NULL REFERENCES users(id),
  vehicle_id    UUID NOT NULL REFERENCES vehicles(id),
  match_id      UUID REFERENCES matches(id),
  parent_bid_id UUID REFERENCES bids(id),            -- counter-offer chain
  amount_uzs    BIGINT NOT NULL CHECK (amount_uzs > 0),
  message       TEXT,
  status        bid_status NOT NULL DEFAULT 'PENDING',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_bid_load ON bids (load_id, status, amount_uzs);

-- ============ EXECUTION ============
CREATE TABLE trips (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  load_id           UUID NOT NULL UNIQUE REFERENCES cargo_loads(id),
  vehicle_id        UUID NOT NULL REFERENCES vehicles(id),
  carrier_id        UUID NOT NULL REFERENCES users(id),
  shipper_id        UUID NOT NULL REFERENCES users(id),
  agreed_price_uzs  BIGINT NOT NULL,
  status            trip_status NOT NULL DEFAULT 'ASSIGNED',
  planned_km        NUMERIC(8,2) NOT NULL,
  actual_km         NUMERIC(8,2),
  empty_km_saved    NUMERIC(8,2) NOT NULL DEFAULT 0,
  co2_saved_kg      NUMERIC(9,2) NOT NULL DEFAULT 0,
  started_at        TIMESTAMPTZ, completed_at TIMESTAMPTZ,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE trip_events (
  id         BIGSERIAL PRIMARY KEY,
  trip_id    UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
  status     trip_status NOT NULL,
  location   geography(Point,4326),
  note       TEXT, photo_url TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_tripev ON trip_events (trip_id, created_at DESC);

CREATE TABLE vehicle_positions (
  id          BIGSERIAL PRIMARY KEY,
  vehicle_id  UUID NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  location    geography(Point,4326) NOT NULL,
  speed_kmh   NUMERIC(5,1), heading SMALLINT,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_vpos ON vehicle_positions (vehicle_id, recorded_at DESC);

CREATE TABLE ratings (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  trip_id    UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
  rater_id   UUID NOT NULL REFERENCES users(id),
  ratee_id   UUID NOT NULL REFERENCES users(id),
  score      SMALLINT NOT NULL CHECK (score BETWEEN 1 AND 5),
  comment    TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (trip_id, rater_id)
);

-- ============ COMMERCE LAYER (differentiator) ============
CREATE TABLE trade_listings (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  seller_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title          VARCHAR(200) NOT NULL,
  category       VARCHAR(80) NOT NULL,        -- e.g. 'cotton','fruit','cement','textile'
  quantity       NUMERIC(12,2) NOT NULL,
  unit           VARCHAR(16) NOT NULL,        -- 'kg','ton','pallet','m3'
  unit_price_uzs BIGINT NOT NULL,
  location       geography(Point,4326) NOT NULL,
  city           VARCHAR(80) NOT NULL,
  available_from TIMESTAMPTZ NOT NULL,
  available_until TIMESTAMPTZ NOT NULL,
  status         listing_status NOT NULL DEFAULT 'ACTIVE',
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_listing_loc ON trade_listings USING GIST (location);
CREATE INDEX idx_listing_cat ON trade_listings (category, status);

CREATE TABLE trade_requests (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  buyer_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  category          VARCHAR(80) NOT NULL,
  quantity          NUMERIC(12,2) NOT NULL,
  unit              VARCHAR(16) NOT NULL,
  max_unit_price_uzs BIGINT NOT NULL,
  delivery_location geography(Point,4326) NOT NULL,
  delivery_city     VARCHAR(80) NOT NULL,
  needed_by         TIMESTAMPTZ NOT NULL,
  status            listing_status NOT NULL DEFAULT 'ACTIVE',
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_req_loc ON trade_requests USING GIST (delivery_location);

-- The bundled trade + transport quote. This is the slide judges remember.
CREATE TABLE trade_matches (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id          UUID NOT NULL REFERENCES trade_listings(id) ON DELETE CASCADE,
  request_id          UUID NOT NULL REFERENCES trade_requests(id) ON DELETE CASCADE,
  score               NUMERIC(5,4) NOT NULL,
  score_breakdown     JSONB NOT NULL,
  matched_quantity    NUMERIC(12,2) NOT NULL,
  goods_cost_uzs      BIGINT NOT NULL,
  logistics_cost_uzs  BIGINT NOT NULL,
  total_landed_uzs    BIGINT NOT NULL,
  suggested_vehicle_id UUID REFERENCES vehicles(id),
  distance_km         NUMERIC(8,2) NOT NULL,
  status              match_status NOT NULL DEFAULT 'SUGGESTED',
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (listing_id, request_id)
);
```

---

## 6. ⭐ AI Matching Engine — full specification

Three layers. Never collapse them; the layering is the story you tell judges.

### Layer 1 — Hard constraints (PostGIS, in SQL)

Runs in the database. Reduces thousands of vehicles to tens. Implement as
`backend/app/matching/filters.py` issuing this query:

```sql
CREATE OR REPLACE FUNCTION candidate_vehicles(
    p_load_id UUID,
    p_radius_km NUMERIC DEFAULT 300
) RETURNS TABLE (
    vehicle_id UUID, carrier_id UUID, deadhead_km NUMERIC,
    capacity_kg INT, volume_m3 NUMERIC, cost_per_km_uzs BIGINT,
    carrier_rating NUMERIC, status vehicle_status,
    home_base geography, current_location geography
) LANGUAGE sql STABLE AS $$
  SELECT v.id, v.carrier_id,
         ROUND((ST_Distance(v.current_location, l.pickup_location)/1000 * 1.32)::numeric, 2),
         v.capacity_kg, v.volume_m3, v.cost_per_km_uzs,
         u.rating, v.status, v.home_base, v.current_location
  FROM vehicles v
  JOIN users u ON u.id = v.carrier_id
  CROSS JOIN LATERAL (SELECT * FROM cargo_loads WHERE id = p_load_id) l
  WHERE v.status IN ('AVAILABLE','RETURNING_EMPTY')
    AND v.current_location IS NOT NULL
    -- geospatial prefilter (uses GIST index)
    AND ST_DWithin(v.current_location, l.pickup_location, p_radius_km * 1000)
    -- capacity
    AND v.capacity_kg >= l.weight_kg
    AND v.volume_m3  >= l.volume_m3
    -- vehicle type compatibility
    AND (cardinality(l.allowed_v_types) = 0 OR v.v_type = ANY(l.allowed_v_types))
    -- hazardous permit
    AND (NOT l.requires_adr OR (v.has_adr AND l.adr_class = ANY(v.adr_classes)))
    -- temperature envelope for reefer cargo
    AND (l.temp_min_c IS NULL OR (v.temp_min_c <= l.temp_min_c AND v.temp_max_c >= l.temp_max_c))
    -- time feasibility: can it physically reach pickup before window closes?
    AND v.available_from
        + make_interval(hours => (ST_Distance(v.current_location, l.pickup_location)/1000*1.32/60))
        <= l.pickup_until
$$;
```

**Rule:** never load all vehicles into Python. If a constraint can be expressed
in SQL, it belongs in Layer 1.

### Layer 2 — Weighted scoring (Python, explainable)

`backend/app/matching/weights.py`:

```python
@dataclass(frozen=True)
class MatchWeights:
    proximity:        float = 0.28   # closer truck = less deadhead
    backhaul:         float = 0.20   # ⭐ the differentiator
    price_fit:        float = 0.18   # carrier cost vs shipper budget
    reliability:      float = 0.14   # rating + completed trips
    capacity_fit:     float = 0.12   # penalize hauling 2t in a 40t truck
    cargo_affinity:   float = 0.08   # carrier's history with this cargo type
    def validate(self): assert abs(sum(astuple(self)) - 1.0) < 1e-6
```

Each component returns a value **normalized to [0,1]**, higher = better:

| Component | Formula |
|---|---|
| `proximity` | `exp(-deadhead_km / 150)` — smooth decay, no hard cliff |
| `backhaul` | `1.0` if the load's dropoff is within 100 km of the vehicle's `home_base` **and** the vehicle heading is broadly homeward; scaled by `cos(angle)` between load direction and home direction, floored at 0. Vehicles with `status='RETURNING_EMPTY'` get a ×1.25 multiplier capped at 1.0. |
| `price_fit` | carrier cost = `total_km × cost_per_km_uzs`. Score = `1` if cost ≤ `budget_min`, linear decay to `0` at `budget_max × 1.15`. |
| `reliability` | `0.7 × (rating-1)/4 + 0.3 × min(completed_trips/50, 1)` |
| `capacity_fit` | `utilization = max(weight_kg/capacity_kg, volume_m3/veh_volume)`; score = `utilization` capped at 1 (rewards filling the truck) |
| `cargo_affinity` | share of carrier's past delivered trips with same `cargo_type`, Laplace-smoothed: `(n_same+1)/(n_total+3)` |

`total_score = Σ weight_i × component_i`

**Explainability is mandatory.** Every match stores `score_breakdown` JSONB:

```json
{
  "proximity":   {"raw_km": 42.1, "norm": 0.755, "weight": 0.28, "contribution": 0.2114},
  "backhaul":    {"raw": true,    "norm": 1.000, "weight": 0.20, "contribution": 0.2000}
}
```

…and `explanation` string keys the frontend renders as chips, e.g.
`"BACKHAUL_ELIMINATES_240KM"`, `"WITHIN_BUDGET"`, `"TOP_RATED_CARRIER"`,
`"93_PERCENT_TRUCK_UTILIZATION"`. **Never show a black-box number.** Judges
reward transparent AI; a bare "97% match" reads as fake.

### Layer 3 — Global assignment (batch optimization)

Greedy per-load matching is locally optimal but globally wasteful — two loads
may fight over the same truck. Once per cycle (and for the demo's "Optimize
Fleet" button), build a cost matrix `C[i][j] = 1 - score(load_i, vehicle_j)`,
set infeasible pairs to a large constant, and solve:

```python
from scipy.optimize import linear_sum_assignment
row, col = linear_sum_assignment(cost_matrix)
```

Report the delta: *"Greedy assignment: 4,180 empty km. Optimized: 2,940 km.
**–29.7%**."* That single before/after number is the strongest slide in the deck.

If time remains, extend to OR-Tools VRP for multi-stop consolidation. Do not
start this until everything else is deployed and working.

### Engine public API

```python
async def match_load(session, load_id: UUID, *, top_n: int = 10,
                     weights: MatchWeights = DEFAULT) -> list[MatchResult]
async def match_fleet(session, load_ids: list[UUID]) -> FleetAssignment
async def match_trade(session, request_id: UUID) -> list[TradeMatchResult]
```

Target latency: **< 400 ms** for `match_load` on 5,000 vehicles. Cache results
in Redis keyed `match:{load_id}:{weights_hash}` for 120 s.

---

## 7. API surface (v1)

```
POST   /api/v1/auth/otp/request        {phone}
POST   /api/v1/auth/otp/verify         {phone, code} -> {access, refresh, user}
POST   /api/v1/auth/refresh
GET    /api/v1/me

POST   /api/v1/loads                   create load (auto-computes route_km)
GET    /api/v1/loads                   filters: status, city, radius, type
GET    /api/v1/loads/{id}
POST   /api/v1/loads/{id}/match        ⭐ run engine, persist matches, return ranked
GET    /api/v1/loads/{id}/matches

POST   /api/v1/vehicles
PATCH  /api/v1/vehicles/{id}/position  {lat,lng,speed,heading}
GET    /api/v1/vehicles/nearby         ?lat&lng&radius_km

POST   /api/v1/bids                    place / counter
POST   /api/v1/bids/{id}/accept        -> creates trip, sets load MATCHED

POST   /api/v1/trips/{id}/events       status transitions
GET    /api/v1/trips/active

POST   /api/v1/trade/listings
POST   /api/v1/trade/requests
POST   /api/v1/trade/requests/{id}/match   ⭐ bundled goods + transport quote

GET    /api/v1/analytics/impact        ⭐ empty_km_saved, co2_saved, ton_km,
                                          avg_match_seconds, match_acceptance_rate
GET    /api/v1/analytics/optimizer     greedy vs optimized comparison

WS     /api/v1/ws/fleet                live vehicle positions
```

Conventions: snake_case JSON, cursor pagination `?cursor=&limit=`,
errors as `{"error":{"code":"LOAD_NOT_FOUND","message":"...","field":null}}`.

---

## 8. Seed data (build this early — an empty marketplace demos terribly)

`backend/app/seed/geo_uz.py` — real coordinates:

```python
CITIES = {
  "Tashkent":  (41.2995, 69.2401),  "Samarkand": (39.6270, 66.9750),
  "Bukhara":   (39.7747, 64.4286),  "Namangan":  (40.9983, 71.6726),
  "Andijan":   (40.7821, 72.3442),  "Nukus":     (42.4531, 59.6103),
  "Fergana":   (40.3842, 71.7843),  "Qarshi":    (38.8606, 65.7847),
  "Termez":    (37.2242, 67.2783),  "Urgench":   (41.5500, 60.6333),
  "Navoiy":    (40.0844, 65.3792),  "Jizzakh":   (40.1158, 67.8422),
  "Guliston":  (40.4897, 68.7842),  "Khiva":     (41.3775, 60.3639),
}
CORRIDORS = [("Tashkent","Samarkand"),("Samarkand","Bukhara"),
             ("Bukhara","Urgench"),("Urgench","Nukus"),
             ("Tashkent","Andijan"),("Tashkent","Qarshi"),("Qarshi","Termez")]
```

Generate: **60 carriers / 90 vehicles / 120 open loads / 40 trade listings /
25 trade requests / 200 completed trips** (history powers ratings, cargo
affinity, and the analytics page). Weight the distribution so Tashkent is the
gravity center and there is a visible **deadhead problem** on the return legs —
the seed must contain the problem the product solves. Idempotent, seeded RNG
(`random.Random(42)`) so the demo is identical every run.

Demo accounts: `+998901111111` (shipper), `+998902222222` (carrier),
`+998903333333` (buyer). OTP `000000` when `DEMO_MODE=true`.

---

## 9. Frontend rules

- **Dark, dense, operational** aesthetic — logistics control room, not SaaS pastel.
  Base `zinc-950`, surfaces `zinc-900`, accent `emerald-400` (matches/savings),
  warning `amber-400`, route lines `sky-400`.
- Numbers are the hero. Big tabular figures, `tabular-nums`, animated counters.
- Format UZS as `12 400 000 so'm` (space separators, never `$`).
- Every AI output shows its reasoning inline — score bar + reason chips.
- The **match results page** is the product. Rank cards, animated score bars,
  a map showing deadhead saved as a dashed red line collapsing into a solid
  green route. This is the screenshot that goes in the deck.
- All lists render skeletons, never spinners. Never a blank state during demo.
- Mobile responsive down to 390 px — judges will open it on a phone.

---

## 10. Demo script (build backwards from this)

1. **Landing** — one line: *"Uzbekistan's trucks drive 40% of their kilometers empty. We fix that with AI."*
2. Log in as shipper → **post a load** Tashkent → Bukhara, 18 t cotton.
3. Hit **Find AI Matches** → ranked carriers appear in < 1 s, each with a score breakdown and a plain-language reason.
4. Point at rank #1: *"This truck is already returning empty to Bukhara. Matching it eliminates 240 empty kilometers."* → map animates.
5. Accept → trip created → switch to carrier view → live tracking on the map.
6. **Trade tab** — buyer needs 20 t cotton in Bukhara; platform returns seller + truck + total landed cost in one quote.
7. **Impact dashboard** — empty km saved, CO₂ avoided, sum returned to drivers; hit **Optimize Fleet** to show greedy vs optimal (–29.7%).
8. Close on market size and the pilot-ready claim.

Anything not on this list is out of scope until it is deployed and working.

---

## 11. Working agreement for Claude Code

- Read this file before every task. Do not restate it back at me.
- Work in the order given in `BUILD_PROMPTS.md`. Finish and verify a phase
  before starting the next.
- After each phase print: files changed, how to run it, what is next. Nothing else.
- Ask before adding any dependency not listed in §2.
- Never leave `TODO`, `pass`, or mock data in a code path the demo touches.
- If a task cannot be finished in its time box, **cut scope and say so** — do
  not silently deliver something half-wired.
- Type hints on every Python function. TypeScript `strict`, zero `any`.
- Commit per phase: `feat(matching): weighted scoring with explainability`.
