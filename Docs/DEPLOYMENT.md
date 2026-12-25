# Deployment

Two Vercel projects from one repository:

| Project | Root directory | Runtime | What it serves |
|---|---|---|---|
| `wami-web` | `apps/web` | Next.js | the browser app |
| `wami-api` | `apps/api` | Python (FastAPI ASGI) | `/api/v1/*` |

The API is a plain ASGI app, so the same code runs under `uvicorn` locally and as a
Vercel Python function. `apps/api/api/index.py` is the function entry point and
`apps/api/requirements.txt` is generated with:

```bash
cd apps/api
uv export --frozen --no-dev --no-hashes --offline -o requirements.txt
```

Regenerate `requirements.txt` every time `uv.lock` changes. Vercel reads
`requirements.txt`, not `pyproject.toml` or `uv.lock`.

## API project settings

- Framework preset: Other
- Root directory: `apps/api`
- Python version: 3.12 (the app requires `>=3.12,<3.14`)
- Build command: none (leave empty)
- Install command: default (`pip install -r requirements.txt`)

`apps/api/vercel.json` rewrites every path to the function and sets
`maxDuration` to 60 seconds. The default 10 second limit is too low: `POST
/public/verify/{token}/search` can spend about 26 seconds on three Nominatim
queries, and a slow DeepSeek turn plus the frontend's 30 second timeout can
exceed 10 seconds.

## API environment variables

Set these in the `wami-api` project. None of them may start with `NEXT_PUBLIC_`.

| Variable | Value |
|---|---|
| `APP_ENV` | `production` |
| `FRONTEND_ORIGIN` | the deployed web origin, exactly, with no trailing slash, for example `https://wami-xyz.vercel.app` |
| `VERIFICATION_TOKEN_PEPPER` | a fresh 32+ character random string, not the local one |
| `VERIFICATION_LINK_BASE_URL` | same as `FRONTEND_ORIGIN`; used to build customer links |
| `SUPABASE_URL` | `https://cakwjjhfdtsanbgpqbux.supabase.co` |
| `SUPABASE_SERVICE_ROLE_KEY` | the rotated service role key |
| `SUPABASE_JWT_SECRET` | the rotated JWT secret |
| `LLM_PROVIDER` | `deepseek` |
| `LLM_API_KEY` | the rotated DeepSeek key |
| `LLM_BASE_URL` | `https://api.deepseek.com` |
| `LLM_MODEL` | `deepseek-flash` |
| `LLM_TIMEOUT_SECONDS` | `30` |
| `DEV_AUTH_BYPASS` | `false` (the app refuses it outside development anyway) |
| `MAPS_USER_AGENT` | `WamiAI/0.1 (your contact email)`; Nominatim requires a real contact |

CORS allows exactly one origin, `FRONTEND_ORIGIN`. Vercel preview URLs will be
blocked by CORS; test against the production web origin.

## Wiring the frontend to the API

In the `wami-web` project add:

```
NEXT_PUBLIC_API_BASE_URL=https://<wami-api-domain>/api/v1
```

Then redeploy the web project. `NEXT_PUBLIC_*` values are baked in at build time,
so changing the variable does nothing until the next build.

## Checks after deploy

```bash
curl -s https://<wami-api-domain>/api/v1/health
```

Expect HTTP 200 with `"database": "ready"`. `"unavailable"` means the Supabase URL
or service key is wrong. Then open the deployed frontend and load `/deliveries`;
an 8 second timeout on the first request means the API is cold or unreachable.

## Limits and alternatives

- Vercel Hobby is for non-commercial use. A public demo is fine; a live product is not.
- Vercel functions are stateless and cold start in about a second, so the frontend's
  8 second request timeouts survive.
- Render free tier sleeps after idle. Its 30 to 50 second cold start would break
  every 8 second timeout in `apps/web/src/lib/api.ts`, so it was not used. If the
  project moves to Render or Fly later, raise those timeouts first.
