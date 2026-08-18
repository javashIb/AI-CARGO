#!/usr/bin/env bash
# Build, migrate, seed and restart the production stack.
#
#   ./deploy.sh          full deploy
#   ./deploy.sh --no-seed  keep existing data (use once you have real users)
set -euo pipefail

COMPOSE="docker compose -f docker-compose.prod.yml"
SEED=1
[[ "${1:-}" == "--no-seed" ]] && SEED=0

if [[ ! -f .env.prod ]]; then
  echo "error: .env.prod is missing. Copy .env.example and fill it in." >&2
  exit 1
fi
set -a; source .env.prod; set +a

for required in DOMAIN ACME_EMAIL POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB JWT_SECRET; do
  if [[ -z "${!required:-}" ]]; then
    echo "error: $required is not set in .env.prod" >&2
    exit 1
  fi
done

# A default secret in production would be a live vulnerability, not a warning.
if [[ "$JWT_SECRET" == "dev-secret-change-in-production" ]]; then
  echo "error: JWT_SECRET is still the development default. Generate one:" >&2
  echo "  openssl rand -hex 32" >&2
  exit 1
fi

# Demo mode is a deliberate stage setting, so it is allowed — but never by
# accident. Leaving it unset now means it is off.
if [[ "${DEMO_MODE:-false}" == "true" ]]; then
  echo "warning: DEMO_MODE=true — the OTP is 000000, /auth/demo signs in as" >&2
  echo "         any seeded persona, and /demo/reset will wipe the database" >&2
  echo "         without authentication. Correct for a stage demo only." >&2
  read -r -p "         Continue? [y/N] " confirm
  [[ "$confirm" == "y" || "$confirm" == "Y" ]] || exit 1
fi

if [[ -z "${TELEGRAM_GATEWAY_TOKEN:-}" && "${DEMO_MODE:-false}" != "true" ]]; then
  echo "error: TELEGRAM_GATEWAY_TOKEN is not set and DEMO_MODE is off, so no" >&2
  echo "       one-time code can be delivered and nobody can sign in." >&2
  echo "       Get one at gatewayapi.telegram.org -> Account -> API token." >&2
  exit 1
fi

echo "==> building"
$COMPOSE build

echo "==> starting data services"
$COMPOSE up -d postgres redis

echo "==> waiting for postgres"
until $COMPOSE exec -T postgres pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" >/dev/null 2>&1; do
  sleep 2
done

echo "==> migrating"
$COMPOSE run --rm api alembic upgrade head

if [[ $SEED -eq 1 ]]; then
  echo "==> seeding"
  $COMPOSE run --rm api python -m app.seed.seed
fi

echo "==> starting application"
$COMPOSE up -d api web caddy

echo "==> waiting for the API to report healthy"
for _ in $(seq 1 30); do
  if $COMPOSE exec -T api curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    echo "    healthy"
    break
  fi
  sleep 2
done

echo
echo "deployed:  https://${DOMAIN}"
echo "api docs:  https://${DOMAIN}/docs"
echo
echo "Start the position simulator before going on stage:"
echo "  $COMPOSE --profile demo up -d simulator"
