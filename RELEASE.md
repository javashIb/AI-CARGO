# Releasing AI-CARGO

Everything here is runnable once the credentials in "What only you can supply"
exist. Nothing in this file creates a secret.

---

## 1. What only you can supply

| Secret | Where it comes from | Used by |
|---|---|---|
| `JWT_SECRET` | `openssl rand -hex 32` | API. The app **refuses to start** with the repo default once `DATABASE_URL` is not local |
| `DATABASE_URL` | Neon → project → Connection string | API + migrations |
| `TELEGRAM_GATEWAY_TOKEN` | gatewayapi.telegram.org → Account → API token | OTP delivery. Without it codes are generated and never sent |
| `BLOB_READ_WRITE_TOKEN` | Vercel → Storage → Blob → connect | Document uploads on serverless |
| `POSTGRES_PASSWORD` | yours (VPS deploy only) | Postgres container |
| Upload keystore | `keytool`, below | Signing the AAB |

The Gateway token authorises billable sends and the keystore password can
never be recovered. Neither belongs in this repository, and neither is
something I should hold.

---

## 2. Migrate the production database

The API and Alembic now share one TLS decision and one URL-normalising path,
so this is the whole procedure:

```bash
cd backend
DATABASE_URL='postgresql://USER:PASS@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require' \
JWT_SECRET='<your generated secret>' \
.venv/bin/python -m alembic upgrade head
```

Notes that were previously landmines:

- Paste Neon's string **verbatim**. `postgres://` and `postgresql://` are
  rewritten to `postgresql+asyncpg://`, and `?sslmode=require` is moved out of
  the query string into `connect_args` — asyncpg rejects it as a parameter.
- A password containing `%` (Neon produces these) is safe. The URL no longer
  passes through configparser, which treats `%` as interpolation and used to
  fail before any connection was attempted.
- `JWT_SECRET` is required even for a migration, because settings are
  validated at import.

Verify:

```bash
DATABASE_URL='...' JWT_SECRET='...' .venv/bin/python -m alembic current   # -> 0004 (head)
curl -s https://YOUR-HOST/health | python3 -m json.tool
```

`/health` reports `database`, `redis`, `demo_mode`, `debug` and an
`insecure_configuration` list. That list must be **empty** in production.

---

## 3. Backend environment

Set on the host (Vercel project settings, or `.env.prod` for the VPS):

```
DATABASE_URL=...            # Neon
JWT_SECRET=...              # openssl rand -hex 32
DEMO_MODE=false             # true = OTP 000000, one-click persona login,
                            #        and an unauthenticated /demo/reset
DEBUG=false                 # true = insecure cookie, tracebacks, OTP in logs
CORS_ORIGINS=https://your-domain
TELEGRAM_GATEWAY_TOKEN=...
TELEGRAM_SENDER_USERNAME=   # optional, without the @
BLOB_READ_WRITE_TOKEN=...   # serverless only; without it uploads vanish
PUBLIC_BASE_URL=https://your-domain
```

`DEMO_MODE` and `DEBUG` default to **off**, so a variable you forget is the
safe value. `deploy.sh` refuses to run without `JWT_SECRET`, asks for
confirmation on `DEMO_MODE=true`, and refuses a non-demo deploy with no
Telegram token.

---

## 4. Android release

Create the upload key once. **Back up the keystore and its password**: lose
them and no further update to this listing can ever be published.

```bash
keytool -genkey -v -keystore ~/ai-cargo-upload.jks \
        -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

`mobile/android/key.properties` (git-ignored, never committed):

```
storeFile=/Users/you/ai-cargo-upload.jks
storePassword=...
keyAlias=upload
keyPassword=...
```

Bump `version:` in `mobile/pubspec.yaml` — the number after `+` must increase
for **every** upload — then build:

```bash
cd mobile
flutter build appbundle --release \
  --dart-define=API_BASE_URL=https://your-domain \
  --obfuscate --split-debug-info=build/symbols
```

`API_BASE_URL` is required. There is no production default: a build without it
throws at launch with the command to fix it, rather than silently talking to
whichever host someone hardcoded once.

Keep `build/symbols` for the version you shipped — obfuscated stack traces
cannot be read without it.

### On the bundle size

The AAB is ~52 MB and that is **not** what anyone downloads. Roughly 71 MB of
it is native debug symbols plus the ProGuard map, which Play uses for crash
symbolication and strips before delivery. Play then serves one ABI per device:

| | uncompressed |
|---|---|
| debug symbols + ProGuard map (stripped by Play) | ~82 MB |
| arm64-v8a native libs | 18.9 MB |
| dex + resources + assets | 2.1 MB |
| **what an arm64 phone downloads** | **~21 MB**, compressed further by Play |

Dropping the symbols would shrink the upload and make every native crash
report unreadable. Not worth it.
