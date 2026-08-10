"""How a load will be paid for.

CLAUDE.md §5 has no payment column — the web demo never asked, because payments
themselves are on the §1 cut list. But *how* a shipper intends to pay is not a
payment feature: it is a filter a driver uses before deciding whether a job is
worth taking at all. Cash on delivery and a bank transfer thirty days later are
very different propositions for someone financing their own fuel.

Stored as an enum rather than free text so it can be filtered on and translated
in the app; a VARCHAR would collect "naqd", "Naqd", "cash", "нал" within a week.

Revision ID: 0004
Revises: 0003
"""

from __future__ import annotations

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def run_block(block: str) -> None:
    """Execute a SQL block one statement at a time, comments stripped first."""
    lines = [line.split("--", 1)[0] for line in block.splitlines()]
    for statement in "\n".join(lines).split(";"):
        stripped = statement.strip()
        if stripped:
            op.execute(stripped)


UPGRADE = """
CREATE TYPE payment_type AS ENUM
  ('CASH','BANK_TRANSFER','CARD','DEFERRED');

ALTER TABLE cargo_loads
  ADD COLUMN payment_type payment_type NOT NULL DEFAULT 'CASH';

-- Drivers filter on this, and the seeded market is large enough that a
-- sequential scan on every search would show.
CREATE INDEX idx_load_payment ON cargo_loads (payment_type)
  WHERE status = 'OPEN';
"""

DOWNGRADE = """
DROP INDEX IF EXISTS idx_load_payment;
ALTER TABLE cargo_loads DROP COLUMN IF EXISTS payment_type;
DROP TYPE IF EXISTS payment_type;
"""


def upgrade() -> None:
    run_block(UPGRADE)


def downgrade() -> None:
    run_block(DOWNGRADE)
