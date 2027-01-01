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
