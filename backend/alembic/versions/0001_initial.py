"""initial schema — enums, 13 tables, indexes, candidate_vehicles()

The DDL below is the authoritative schema from CLAUDE.md §5 and the Layer 1
filter function from §6, executed verbatim rather than generated from the
models. The models in app/models/ mirror this; this file is the source of truth.

Revision ID: 0001
Revises:
Create Date: 2026-07-28
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


EXTENSIONS = """
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
"""

ENUMS = """
CREATE TYPE user_role      AS ENUM ('SHIPPER','CARRIER','BUYER','SELLER','ADMIN');
CREATE TYPE vehicle_type   AS ENUM ('TENT','REEFER','FLATBED','TANKER','CONTAINER','DUMP','BOX','LOWBOY');
CREATE TYPE vehicle_status AS ENUM ('AVAILABLE','EN_ROUTE','RETURNING_EMPTY','MAINTENANCE','OFFLINE');
CREATE TYPE cargo_type     AS ENUM ('GENERAL','PERISHABLE','FRAGILE','HAZARDOUS','BULK','LIQUID','OVERSIZED','LIVESTOCK');
CREATE TYPE load_status    AS ENUM ('DRAFT','OPEN','MATCHED','IN_TRANSIT','DELIVERED','CANCELLED','EXPIRED');
CREATE TYPE match_status   AS ENUM ('SUGGESTED','VIEWED','BID_PLACED','ACCEPTED','REJECTED','EXPIRED');
CREATE TYPE bid_status     AS ENUM ('PENDING','ACCEPTED','REJECTED','WITHDRAWN','COUNTERED');
CREATE TYPE trip_status    AS ENUM ('ASSIGNED','AT_PICKUP','LOADED','IN_TRANSIT','AT_DROPOFF','DELIVERED','CANCELLED');
CREATE TYPE listing_status AS ENUM ('ACTIVE','RESERVED','SOLD','EXPIRED');
"""

IDENTITY = """
CREATE TABLE users (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phone           VARCHAR(20) UNIQUE NOT NULL,
  full_name       VARCHAR(160) NOT NULL,
  company_name    VARCHAR(160),
  tax_id          VARCHAR(32),
  password_hash   TEXT,
  roles           user_role[] NOT NULL DEFAULT '{SHIPPER}',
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
"""

VEHICLES = """
CREATE TABLE vehicles (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  carrier_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plate_number      VARCHAR(20) UNIQUE NOT NULL,
  make_model        VARCHAR(120),
  v_type            vehicle_type NOT NULL,
  capacity_kg       INT NOT NULL CHECK (capacity_kg > 0),
  volume_m3         NUMERIC(7,2) NOT NULL CHECK (volume_m3 > 0),
  length_m          NUMERIC(5,2), width_m NUMERIC(5,2), height_m NUMERIC(5,2),
  has_adr           BOOLEAN NOT NULL DEFAULT FALSE,
  adr_classes       TEXT[] DEFAULT '{}',
  has_gps           BOOLEAN NOT NULL DEFAULT TRUE,
  has_tail_lift     BOOLEAN NOT NULL DEFAULT FALSE,
  temp_min_c        SMALLINT, temp_max_c SMALLINT,
  status            vehicle_status NOT NULL DEFAULT 'AVAILABLE',
  current_location  geography(Point,4326),
  location_updated_at TIMESTAMPTZ,
  home_base         geography(Point,4326) NOT NULL,
  available_from    TIMESTAMPTZ NOT NULL DEFAULT now(),
  cost_per_km_uzs   BIGINT NOT NULL DEFAULT 3200,
  fuel_l_per_100km  NUMERIC(5,2) NOT NULL DEFAULT 32.0,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_veh_loc      ON vehicles USING GIST (current_location);
CREATE INDEX idx_veh_home     ON vehicles USING GIST (home_base);
CREATE INDEX idx_veh_avail    ON vehicles (status, v_type, capacity_kg);
"""

LOADS = """
CREATE TABLE cargo_loads (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  shipper_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title             VARCHAR(200) NOT NULL,
  description       TEXT,
  c_type            cargo_type NOT NULL DEFAULT 'GENERAL',
  weight_kg         INT NOT NULL CHECK (weight_kg > 0),
  volume_m3         NUMERIC(7,2) NOT NULL CHECK (volume_m3 > 0),
  allowed_v_types   vehicle_type[] NOT NULL DEFAULT '{}',
  requires_adr      BOOLEAN NOT NULL DEFAULT FALSE,
  adr_class         VARCHAR(8),
  temp_min_c        SMALLINT, temp_max_c SMALLINT,
  pickup_location   geography(Point,4326) NOT NULL,
  pickup_address    VARCHAR(300) NOT NULL,
  pickup_city       VARCHAR(80) NOT NULL,
  dropoff_location  geography(Point,4326) NOT NULL,
  dropoff_address   VARCHAR(300) NOT NULL,
  dropoff_city      VARCHAR(80) NOT NULL,
  route_km          NUMERIC(8,2) NOT NULL,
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
"""

AI_OUTPUT = """
CREATE TABLE matches (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  load_id            UUID NOT NULL REFERENCES cargo_loads(id) ON DELETE CASCADE,
  vehicle_id         UUID NOT NULL REFERENCES vehicles(id)    ON DELETE CASCADE,
  carrier_id         UUID NOT NULL REFERENCES users(id)       ON DELETE CASCADE,
  rank               SMALLINT NOT NULL,
  total_score        NUMERIC(5,4) NOT NULL,
  score_breakdown    JSONB NOT NULL,
  explanation        TEXT[] NOT NULL DEFAULT '{}',
  deadhead_km        NUMERIC(8,2) NOT NULL,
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
  parent_bid_id UUID REFERENCES bids(id),
  amount_uzs    BIGINT NOT NULL CHECK (amount_uzs > 0),
  message       TEXT,
  status        bid_status NOT NULL DEFAULT 'PENDING',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_bid_load ON bids (load_id, status, amount_uzs);
"""

EXECUTION = """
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
"""

COMMERCE = """
CREATE TABLE trade_listings (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  seller_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title          VARCHAR(200) NOT NULL,
  category       VARCHAR(80) NOT NULL,
  quantity       NUMERIC(12,2) NOT NULL,
  unit           VARCHAR(16) NOT NULL,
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
"""

# Layer 1 of the matching engine (CLAUDE.md §6). Hard constraints only —
# everything expressible in SQL stays in the database so Python never sees
# more than a few dozen candidate rows.
CANDIDATE_VEHICLES = """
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
    -- time feasibility: can it physically reach pickup before the window closes?
    --
    -- NOTE: CLAUDE.md §6 writes this as make_interval(hours => <expr>), which
    -- does not compile: make_interval's `hours` parameter is int, and the
    -- expression is double precision. Casting to int would truncate every
    -- journey down to whole hours; multiplying by interval '1 hour' keeps the
    -- fractional part and is otherwise identical.
    AND v.available_from
        + ((ST_Distance(v.current_location, l.pickup_location)/1000*1.32/60) * interval '1 hour')
        <= l.pickup_until
$$;
"""

# Reverse dependency order.
DROP_TABLES = [
    "trade_matches",
    "trade_requests",
    "trade_listings",
    "ratings",
    "vehicle_positions",
    "trip_events",
    "trips",
    "bids",
    "matches",
    "cargo_loads",
    "vehicles",
    "otp_codes",
    "users",
]

DROP_ENUMS = [
    "listing_status",
    "trip_status",
    "bid_status",
    "match_status",
    "load_status",
    "cargo_type",
    "vehicle_status",
    "vehicle_type",
    "user_role",
]


def run_block(block: str) -> None:
    """Execute a multi-statement DDL block one statement at a time.

    asyncpg sends everything through the extended query protocol, which rejects
    "multiple commands into a prepared statement". None of these blocks contain
    a semicolon inside a literal or a dollar-quoted body, so splitting on `;`
    is safe here — `candidate_vehicles()` is executed whole, separately, for
    exactly that reason.
    """
    for statement in block.split(";"):
        stripped = statement.strip()
        if stripped:
            op.execute(stripped)


def upgrade() -> None:
    run_block(EXTENSIONS)
    run_block(ENUMS)
    run_block(IDENTITY)
    run_block(VEHICLES)
    run_block(LOADS)
    run_block(AI_OUTPUT)
    run_block(EXECUTION)
    run_block(COMMERCE)
    # Single CREATE FUNCTION with a dollar-quoted body — never split this.
    op.execute(CANDIDATE_VEHICLES)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS candidate_vehicles(UUID, NUMERIC);")
    for table in DROP_TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE;")
    for enum_name in DROP_ENUMS:
        op.execute(f"DROP TYPE IF EXISTS {enum_name};")
    # postgis / pgcrypto are intentionally left installed — other databases in
    # the cluster may depend on them and dropping postgis destroys spatial_ref_sys.
