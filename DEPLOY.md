# DEPLOY.md — YUKAI production deployment

Single VPS, Docker Compose, Caddy for TLS. Target: ~20 minutes from a fresh box
to a live HTTPS URL.

---

## 1. What you need

| | |
|---|---|
| VPS | 2 vCPU / 4 GB RAM / 40 GB disk minimum. The Hungarian solver and PostGIS both want memory. |
| OS | Ubuntu 22.04 or 24.04 LTS |
| Domain | An A record pointing at the VPS IP **before** you start — Caddy needs it to issue the certificate |
| Ports | 80 and 443 open |

> **Architecture note.** `postgis/postgis:16-3.4` ships amd64 only. On an ARM
> VPS (Ampere, Graviton) it runs under emulation and is noticeably slower —
> pick an x86_64 instance.

---

## 2. DNS first

```
A    yukai.uz        -> <VPS_IP>
A    www.yukai.uz    -> <VPS_IP>
```

Verify before deploying, or certificate issuance fails and Caddy will back off:

```bash
dig +short yukai.uz
```

---

## 3. Prepare the box

```bash
ssh root@<VPS_IP>

apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh

# Run the stack as a non-root user.
adduser --disabled-password --gecos "" yukai
usermod -aG docker yukai

ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw --force enable
```

---

## 4. Deploy

```bash
su - yukai
git clone <YOUR_REPO_URL> yukai && cd yukai

cp .env.example .env.prod
nano .env.prod
```

`.env.prod` must contain:

```bash
DOMAIN=yukai.uz
ACME_EMAIL=you@example.com

POSTGRES_USER=yukai
POSTGRES_PASSWORD=<openssl rand -hex 24>
POSTGRES_DB=yukai

JWT_SECRET=<openssl rand -hex 32>     # deploy.sh refuses the dev default
DEMO_MODE=true                        # set false for a real pilot
```

Then:

```bash
chmod +x deploy.sh
./deploy.sh
```

`deploy.sh` builds both images, brings up Postgres and Redis, waits for
readiness, migrates, seeds, starts the app behind Caddy, and blocks until
`/health` answers.

---

## 5. Verify — from a phone on mobile data, not your laptop

Laptop-on-wifi proves nothing about DNS propagation or the certificate.

```bash
curl -sS https://yukai.uz/health          # {"status":"ok","demo_mode":true}
curl -sS https://yukai.uz/api/v1/ping     # {"pong":"v1"}
```

Then open `https://yukai.uz` on a phone over cellular and walk the demo script
in [DEMO.md](DEMO.md) end to end.

---

## 6. Before going on stage

```bash
docker compose -f docker-compose.prod.yml --profile demo up -d simulator
```

Trucks start moving on `/map`. Stop it with:

```bash
docker compose -f docker-compose.prod.yml stop simulator
```

Reset to clean demo data between judging sessions — either the endpoint:

```bash
curl -X POST https://yukai.uz/api/v1/demo/reset
```

or from the shell:

```bash
docker compose -f docker-compose.prod.yml exec api python -m app.seed.seed
```

---

## 7. Operating it

```bash
# logs
docker compose -f docker-compose.prod.yml logs -f api

# database shell
docker compose -f docker-compose.prod.yml exec postgres psql -U yukai -d yukai

# backup (do this before any redeploy that touches the schema)
docker compose -f docker-compose.prod.yml exec -T postgres \
  pg_dump -U yukai yukai | gzip > backups/yukai-$(date +%F-%H%M).sql.gz
```

---

## 8. Rollback

**Application only** (schema unchanged) — the fast path:

```bash
git log --oneline -10
git checkout <LAST_GOOD_SHA>
./deploy.sh --no-seed
```

**Including a migration** — restore the database first, because
`alembic downgrade` on a destructive migration loses data:

```bash
docker compose -f docker-compose.prod.yml stop api web
gunzip -c backups/<CHOSEN>.sql.gz | \
  docker compose -f docker-compose.prod.yml exec -T postgres psql -U yukai -d yukai
git checkout <LAST_GOOD_SHA>
./deploy.sh --no-seed
```

**Total loss** — rebuild from scratch on a new box; `deploy.sh` reproduces the
entire environment, and the seed is deterministic so the demo dataset comes
back byte-identical.

---

## 9. When it goes wrong

| Symptom | Cause | Fix |
|---|---|---|
| Caddy loops on certificate issuance | DNS not propagated, or 80/443 blocked | `dig +short $DOMAIN`, check `ufw status` |
| `api` restarts repeatedly | Postgres not ready, or bad `DATABASE_URL` | `docker compose -f docker-compose.prod.yml logs api` |
| `/map` is blank | Simulator not running, or CARTO tiles blocked by the venue network | Start the simulator; the app still works without tiles |
| Matching returns no candidates | Seed did not run, or pickup windows have expired | Re-run the seed — load windows are relative to seed time |
| Slow matching | ARM VPS emulating the amd64 PostGIS image | Move to x86_64 |

The seed anchors pickup windows to the moment it runs. Left for several days,
open loads age out of their time window and `candidate_vehicles()` legitimately
returns fewer rows. **Re-seed on the morning of the pitch.**
