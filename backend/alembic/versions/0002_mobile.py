"""Schema additions required by the mobile app.

CLAUDE.md §1 cut the admin CMS, document upload and push notifications from the
web build. The mobile specification needs all three, plus a fourth role, a real
driver-verification lifecycle, truck availability listings and dual-currency
pricing. This migration adds them without altering anything 0001 created, so the
deployed web app keeps working untouched.

Two design notes worth stating up front, because they are the decisions someone
reading this later will question:

**Money stays canonical in UZS.** The matching engine, the scoring weights and
every analytics figure compare sums against each other; the moment two rows hold
different units those comparisons are silently wrong. So `budget_min_uzs` and
friends keep their meaning exactly, and dual currency is expressed as *what the
user typed*: a `currency` label plus the `fx_rate_to_uzs` in force at the time.
A load entered as $1,000 at 12,650 stores 12,650,000 UZS and renders back as
$1,000 by division. Nothing downstream changes, and the displayed price cannot
drift from the computed one because it is derived, not stored twice.

**`users.is_verified` survives.** The web app reads it in half a dozen places.
It is now the boolean shadow of `verification_status` — backfilled here, and the
verification service writes both. Making it a generated column would have been
tidier but would break every existing INSERT that sets it.

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def run_block(block: str) -> None:
    """Execute a SQL block one statement at a time.

    asyncpg refuses to "insert multiple commands into a prepared statement", so
    the block is split rather than handed over whole.

    Comments are stripped *before* splitting. 0001 splits the raw text, which
    works only as long as no comment contains a semicolon — the moment one does,
    the split lands mid-sentence and Postgres is asked to execute English. The
    comments here are for whoever reads this file; the database does not need
    them.
    """
    lines = [line.split("--", 1)[0] for line in block.splitlines()]
    for statement in "\n".join(lines).split(";"):
        stripped = statement.strip()
        if stripped:
            op.execute(stripped)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
# Postgres 12+ permits ALTER TYPE ... ADD VALUE inside a transaction block; the
# restriction is that the new label cannot be *used* in the same transaction.
# Nothing below inserts a LOGISTICIAN row or a VAN vehicle, so this is safe.

ENUMS = """
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'LOGISTICIAN';

-- Body types the Uzbek market actually advertises but 0001 has no label for.
ALTER TYPE vehicle_type ADD VALUE IF NOT EXISTS 'ISOTHERMAL';
ALTER TYPE vehicle_type ADD VALUE IF NOT EXISTS 'VAN';
ALTER TYPE vehicle_type ADD VALUE IF NOT EXISTS 'PLATFORM';
ALTER TYPE vehicle_type ADD VALUE IF NOT EXISTS 'OTHER';

CREATE TYPE verification_status AS ENUM
  ('DRAFT','PENDING','APPROVED','REJECTED','SUSPENDED');

CREATE TYPE document_kind AS ENUM
  ('VEHICLE_PHOTO','TECH_PASSPORT_FRONT','TECH_PASSPORT_BACK',
   'DRIVER_LICENSE','OTHER');

CREATE TYPE offer_status AS ENUM ('ACTIVE','BOOKED','EXPIRED','CANCELLED');

CREATE TYPE currency_code AS ENUM ('UZS','USD');

CREATE TYPE device_platform AS ENUM ('ANDROID','IOS','WEB');

CREATE TYPE notification_kind AS ENUM
  ('VERIFICATION_APPROVED','VERIFICATION_REJECTED','NEW_MATCH','NEW_BID',
   'BID_ACCEPTED','TRIP_STATUS','SYSTEM');
"""


# ---------------------------------------------------------------------------
# Driver verification lifecycle
# ---------------------------------------------------------------------------

VERIFICATION = """
ALTER TABLE users
  ADD COLUMN verification_status verification_status NOT NULL DEFAULT 'DRAFT',
  ADD COLUMN rejection_reason    TEXT,
  ADD COLUMN submitted_at        TIMESTAMPTZ,
  ADD COLUMN reviewed_at         TIMESTAMPTZ,
  ADD COLUMN reviewed_by         UUID REFERENCES users(id) ON DELETE SET NULL;

-- Everyone the seed marked verified is already approved; the rest start as a
-- draft. Without this backfill every existing carrier would appear unverified
-- the moment the mobile gate goes live.
UPDATE users SET verification_status = 'APPROVED', reviewed_at = now()
 WHERE is_verified;

-- The admin queue reads exactly this: who is waiting, oldest first.
CREATE INDEX idx_users_verification
  ON users (verification_status, submitted_at)
  WHERE verification_status = 'PENDING';
"""


# ---------------------------------------------------------------------------
# Vehicles: registration detail the mobile form collects
# ---------------------------------------------------------------------------

VEHICLES = """
ALTER TABLE vehicles
  ADD COLUMN make            VARCHAR(60),
  ADD COLUMN model           VARCHAR(60),
  ADD COLUMN production_year SMALLINT
      CHECK (production_year IS NULL OR production_year BETWEEN 1950 AND 2100),
  ADD COLUMN has_trailer     BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN trailer_type    VARCHAR(60),
  ADD COLUMN photo_url       TEXT,
  ADD COLUMN verification_status verification_status NOT NULL DEFAULT 'DRAFT',
  ADD COLUMN rejection_reason TEXT,
  ADD COLUMN submitted_at    TIMESTAMPTZ,
  ADD COLUMN reviewed_at     TIMESTAMPTZ,
  ADD COLUMN reviewed_by     UUID REFERENCES users(id) ON DELETE SET NULL;

-- 0001 stores make and model glued together in one column. Split it so the
-- mobile app can filter on make, keeping make_model populated for the web app
-- that still renders it.
UPDATE vehicles
   SET make  = split_part(make_model, ' ', 1),
       model = NULLIF(substr(make_model, length(split_part(make_model, ' ', 1)) + 2), '')
 WHERE make_model IS NOT NULL AND make IS NULL;

-- Seeded trucks are demo fixtures and are treated as already vetted, otherwise
-- the entire seeded fleet drops out of matching the day verification is enforced.
UPDATE vehicles SET verification_status = 'APPROVED', reviewed_at = now();

CREATE INDEX idx_veh_verification
  ON vehicles (verification_status, submitted_at)
  WHERE verification_status = 'PENDING';
"""


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

DOCUMENTS = """
CREATE TABLE documents (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id     UUID NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
  vehicle_id   UUID          REFERENCES vehicles(id) ON DELETE CASCADE,
  kind         document_kind NOT NULL,
  url          TEXT NOT NULL,
  content_type VARCHAR(80)  NOT NULL,
  size_bytes   INT NOT NULL CHECK (size_bytes > 0),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_doc_owner   ON documents (owner_id, kind);
CREATE INDEX idx_doc_vehicle ON documents (vehicle_id, kind);

-- One current document per slot. Re-uploading a rejected tech passport should
-- replace the old scan, not leave the reviewer guessing which of two is live.
CREATE UNIQUE INDEX idx_doc_vehicle_slot
  ON documents (vehicle_id, kind) WHERE vehicle_id IS NOT NULL;
"""


# ---------------------------------------------------------------------------
# Truck availability listings — the mirror image of cargo_loads
# ---------------------------------------------------------------------------

LISTINGS = """
CREATE TABLE vehicle_listings (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  vehicle_id       UUID NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  carrier_id       UUID NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
  origin_location  geography(Point,4326) NOT NULL,
  origin_city      VARCHAR(80) NOT NULL,
  dest_location    geography(Point,4326),
  dest_city        VARCHAR(80),
  available_from   TIMESTAMPTZ NOT NULL,
  available_until  TIMESTAMPTZ NOT NULL,
  free_capacity_kg INT NOT NULL CHECK (free_capacity_kg > 0),
  free_volume_m3   NUMERIC(7,2) NOT NULL CHECK (free_volume_m3 > 0),
  price_per_km_uzs BIGINT,
  currency         currency_code NOT NULL DEFAULT 'UZS',
  fx_rate_to_uzs   NUMERIC(14,4) NOT NULL DEFAULT 1 CHECK (fx_rate_to_uzs > 0),
  note             TEXT,
  status           offer_status NOT NULL DEFAULT 'ACTIVE',
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (available_until >= available_from)
);
CREATE INDEX idx_vlist_origin ON vehicle_listings USING GIST (origin_location);
CREATE INDEX idx_vlist_dest   ON vehicle_listings USING GIST (dest_location);
CREATE INDEX idx_vlist_active ON vehicle_listings (status, available_from)
  WHERE status = 'ACTIVE';
"""


# ---------------------------------------------------------------------------
# Dual currency
# ---------------------------------------------------------------------------

CURRENCY = """
-- `currency` is a display label and `fx_rate_to_uzs` the rate that was in force
-- when the row was written. The *_uzs columns remain the single source of truth
-- for every comparison, so matching and analytics are unaffected.
ALTER TABLE cargo_loads
  ADD COLUMN currency       currency_code NOT NULL DEFAULT 'UZS',
  ADD COLUMN fx_rate_to_uzs NUMERIC(14,4) NOT NULL DEFAULT 1
      CHECK (fx_rate_to_uzs > 0);

ALTER TABLE bids
  ADD COLUMN currency       currency_code NOT NULL DEFAULT 'UZS',
  ADD COLUMN fx_rate_to_uzs NUMERIC(14,4) NOT NULL DEFAULT 1
      CHECK (fx_rate_to_uzs > 0);

CREATE TABLE fx_rates (
  code       currency_code PRIMARY KEY,
  rate_to_uzs NUMERIC(14,4) NOT NULL CHECK (rate_to_uzs > 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- A seeded rate so the app is never rate-less on first boot. Refreshed from the
-- Central Bank feed when one is configured; a stale rate is recoverable, a
-- missing one blocks every USD-denominated post.
INSERT INTO fx_rates (code, rate_to_uzs) VALUES ('UZS', 1), ('USD', 12650)
  ON CONFLICT (code) DO NOTHING;
"""


# ---------------------------------------------------------------------------
# Push notifications
# ---------------------------------------------------------------------------

PUSH = """
CREATE TABLE device_tokens (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token      TEXT NOT NULL UNIQUE,
  platform   device_platform NOT NULL,
  locale     CHAR(2) NOT NULL DEFAULT 'uz',
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_devtok_user ON device_tokens (user_id);

CREATE TABLE notifications (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  kind       notification_kind NOT NULL,
  title      VARCHAR(160) NOT NULL,
  body       TEXT NOT NULL,
  -- Deep link target, e.g. {"screen":"load","id":"..."} — the mobile app routes
  -- on this rather than parsing the message text.
  payload    JSONB NOT NULL DEFAULT '{}'::jsonb,
  read_at    TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notif_user ON notifications (user_id, created_at DESC);
CREATE INDEX idx_notif_unread ON notifications (user_id) WHERE read_at IS NULL;
"""


def upgrade() -> None:
    run_block(ENUMS)
    run_block(VERIFICATION)
    run_block(VEHICLES)
    run_block(DOCUMENTS)
    run_block(LISTINGS)
    run_block(CURRENCY)
    run_block(PUSH)


DOWNGRADE = """
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS device_tokens;
DROP TABLE IF EXISTS fx_rates;
DROP TABLE IF EXISTS vehicle_listings;
DROP TABLE IF EXISTS documents;

ALTER TABLE bids
  DROP COLUMN IF EXISTS currency,
  DROP COLUMN IF EXISTS fx_rate_to_uzs;
ALTER TABLE cargo_loads
  DROP COLUMN IF EXISTS currency,
  DROP COLUMN IF EXISTS fx_rate_to_uzs;

DROP INDEX IF EXISTS idx_veh_verification;
ALTER TABLE vehicles
  DROP COLUMN IF EXISTS make,
  DROP COLUMN IF EXISTS model,
  DROP COLUMN IF EXISTS production_year,
  DROP COLUMN IF EXISTS has_trailer,
  DROP COLUMN IF EXISTS trailer_type,
  DROP COLUMN IF EXISTS photo_url,
  DROP COLUMN IF EXISTS verification_status,
  DROP COLUMN IF EXISTS rejection_reason,
  DROP COLUMN IF EXISTS submitted_at,
  DROP COLUMN IF EXISTS reviewed_at,
  DROP COLUMN IF EXISTS reviewed_by;

DROP INDEX IF EXISTS idx_users_verification;
ALTER TABLE users
  DROP COLUMN IF EXISTS verification_status,
  DROP COLUMN IF EXISTS rejection_reason,
  DROP COLUMN IF EXISTS submitted_at,
  DROP COLUMN IF EXISTS reviewed_at,
  DROP COLUMN IF EXISTS reviewed_by;

DROP TYPE IF EXISTS notification_kind;
DROP TYPE IF EXISTS device_platform;
DROP TYPE IF EXISTS currency_code;
DROP TYPE IF EXISTS offer_status;
DROP TYPE IF EXISTS document_kind;
DROP TYPE IF EXISTS verification_status;
"""


def downgrade() -> None:
    """Reverses everything except the added enum labels.

    Postgres cannot remove a value from an enum type, so LOGISTICIAN and the new
    vehicle body types stay. They are inert without the code that writes them.
    """
    run_block(DOWNGRADE)
