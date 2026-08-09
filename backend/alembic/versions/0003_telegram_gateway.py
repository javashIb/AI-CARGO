"""Track Telegram Gateway delivery against each OTP.

The code itself is still generated and verified here — see
`app/services/telegram_gateway.py` for why. What the Gateway owns is delivery,
and delivery has state worth keeping: a request_id that can be revoked, and a
status that answers "did the code actually arrive?" when a user says it did not.

Revision ID: 0003
Revises: 0002
"""

from __future__ import annotations

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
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
CREATE TYPE otp_channel AS ENUM ('TELEGRAM','DEMO','LOG');

ALTER TABLE otp_codes
  ADD COLUMN channel             otp_channel NOT NULL DEFAULT 'LOG',
  -- Telegram's identifier for the delivery. Kept so a superseded code can be
  -- revoked rather than left live in someone's Telegram, and so a support
  -- question about a missing code has something to look up.
  ADD COLUMN telegram_request_id TEXT,
  ADD COLUMN delivery_status     VARCHAR(32),
  ADD COLUMN delivery_error      VARCHAR(64);

CREATE INDEX idx_otp_request_id ON otp_codes (telegram_request_id)
  WHERE telegram_request_id IS NOT NULL;
"""

DOWNGRADE = """
DROP INDEX IF EXISTS idx_otp_request_id;
ALTER TABLE otp_codes
  DROP COLUMN IF EXISTS channel,
  DROP COLUMN IF EXISTS telegram_request_id,
  DROP COLUMN IF EXISTS delivery_status,
  DROP COLUMN IF EXISTS delivery_error;
DROP TYPE IF EXISTS otp_channel;
"""


def upgrade() -> None:
    run_block(UPGRADE)


def downgrade() -> None:
    run_block(DOWNGRADE)
