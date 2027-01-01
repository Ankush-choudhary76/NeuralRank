# Public beta deployment — NeuralRank v0.3

**Status:** code and configuration are provided. The administrator must provision the hosting, PostgreSQL database and a Judge0-compatible execution service. A GitHub push is not a deployment. No public judge or hosting URL is bundled.

## Architecture

Browser → HTTPS FastAPI service → PostgreSQL (accounts, sessions, reviews, submissions and quotas) → separately hosted Judge0-compatible execution service.

The frontend never receives database credentials, judge tokens, or hidden expected results. The API compares results against fixtures. Public use **never** falls back to executing submitted code on the application host. Existing local mode still uses Docker.

## 1. PostgreSQL

For a small free-tier beta, create a PostgreSQL database on a provider such as Neon (https://neon.com/). Copy its secure connection string into the hosting provider's **secret environment variables**, not into the repository or a chat message. A connection URL including `sslmode=require` is recommended for a remote database.

Render's own free PostgreSQL expires after 30 days; the default blueprint therefore takes an external database URL. All free plans have quotas, possible pauses and changing terms. Back up important data.

## 2. Code judge

Obtain an **authorized Judge0-compatible API** endpoint and its credentials. The service should support Python, JSON/stdin/stdout, async submission polling, requested time/memory/process limits and disabled network access. Use its documentation to identify its Python language ID. Do not use a shared public demonstration instance for a public application without permission.

The default language ID is 71 (common Judge0 CE Python ID), but installations differ. Standard-library solutions work when the provider supports the runner. NumPy/PyTorch are **not guaranteed**; check the provider's runtime, and install packages in an approved remote worker image if needed.

NeuralRank sends source code and input fixtures to the remote judge. Keep secrets out of code and use a provider with compatible privacy terms. Its runtime isolation is the provider's responsibility. Output, request timing and rate limits are enforced independently by our adapter; no real judge has been tested until credentials are configured and a smoke test passes.

## 3. Render free preview

Connect the GitHub repository to Render (https://dashboard.render.com/). Create a Blueprint from the repository root's `render.yaml`, or create a Python Web Service with:

| Field | Setting |
|---|---|
| Build | `pip install -r requirements.txt` |
| Start | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health | `/healthz` |
| Plan | Free (verify before approval) |

Fill these settings in the **hosting dashboard**:

| Variable | Purpose |
|---|---|
| NR_PUBLIC | 1 |
| DATABASE_URL | Secret PostgreSQL connection URL |
| JUDGE0_URL | Authorized Judge0 HTTPS API root |
| JUDGE0_API_KEY | Secret API credential, if required |
| JUDGE0_AUTH_HEADER | X-Auth-Token by default; X-RapidAPI-Key for a compatible gateway |
| JUDGE0_RAPIDAPI_HOST | Optional provider gateway host header |
| JUDGE0_LANGUAGE_ID | Provider's Python ID, default 71 |
| NR_INVITE_CODE | Long random invite code shared privately with friends |
| NR_DAILY_RUNS_PER_USER | 20 by default; adjust to provider quota |
| NR_DAILY_RUNS_TOTAL | 100 by default; adjust to provider quota |

Do not add real secrets to `.env.example`. Free web service cold starts, bandwidth restrictions and external judge pricing/limits may apply. Review provider settings for spend limits and avoid paid plans unless explicitly approved.

The application supports browsing lessons without signing in. Sign in is required to submit code and store review progress. On first launch, the account may be created with a username and password and the invite code (when configured). There is no email recovery or social OAuth in this beta.

## 4. Verify before sharing the public URL

- Verify `/healthz` returns `{"status":"ok"}`.
- Create a test account and a second account. Confirm submissions/reviews are isolated.
- Run the reference solution for Matrix Transpose; then submit. Validate that all four fixtures pass and hidden inputs/expected outputs are not returned to the browser.
- Submit an intentionally wrong answer, confirm Wrong answer. Run a short controlled timeout test with the administrator's permission. Confirm quota limits and provider logs.
- Sign out and confirm a guest cannot submit via the API. Test the mobile UI, private browsing and logging back in from another device.
- Only then share the actual HTTPS URL with friends.

## Security and operational scope

The beta has scrypt password hashing, opaque hashed session tokens, secure HttpOnly SameSite cookies in hosted mode, same-origin request headers, password attempt rate limits, daily judge quotas and a global in-process judge concurrency gate. Hosting secrets are server-only. Treat this as a small invited beta, not a public high-stakes assessment system. Get a security review and configure external abuse controls, backups, monitoring and password recovery before wider launch. Avoid exposing Docker, unrestricted execution endpoints or a remote judge service lacking independent isolation.

## Tests

`python -m pytest -q` exercises reference solutions, account isolation, session lifecycle, request gating, quotas and a mocked remote judge protocol. CI includes a dedicated PostgreSQL job. A real judge and real hosted browser smoke test remain mandatory before publishing.

### Neon CLI setup (existing project)

Run from the repository root, after installing Node.js, npm and Python 3.12:

```bash
npm install -g neon@latest
neon login
neon init -y --org-id YOUR_ORG_ID --project-id YOUR_PROJECT_ID --branch production --services postgres
neon config plan
neon deploy
python3 -m pip install -r requirements.txt
npm ci
npm run build
```

Use `npx neon@latest` instead of `neon` if global installation fails.
Sign in through the browser on the same machine as the CLI. The local
`.env` or `.env.local` generated by Neon is ignored by Git. FastAPI reads
these files before importing its database settings, with explicitly set
environment variables taking priority. The Python backend uses its existing
psycopg 3 driver directly with the Neon-provided PostgreSQL connection URL;
keep the TLS options on that URL. Neon Auth is not enabled because the app
already manages accounts and sessions.

To verify against Neon, open a terminal with `NR_PUBLIC=0` for the local
HTTP-only smoke test (hosted deployments must use `NR_PUBLIC=1`):

```bash
NR_PUBLIC=0 npm start
```

In a second terminal from the same project, run:

```bash
npm run smoke:db -- --require-postgres
```

The smoke script refuses SQLite in this mode. It exercises HTTP health,
registration, review persistence, logout and login, checks that the review
is actually present in the configured database, and removes its own
disposable account. On HTTPS hosting, use `--url https://your-host` with the
matching database and invite code. The Neon CLI provisions the database, not
the Render web service or the separate execution judge. Configure those
through their respective hosting dashboards.
