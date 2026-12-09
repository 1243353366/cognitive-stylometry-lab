# Backend: Cloudflare Worker + D1

Real analysis backend for cognitive-stylometry-lab. **Not deployed
yet** — this is deploy-ready code. It goes live only when the owner
creates the D1 database, fills in `database_id` in `wrangler.toml`,
sets `API_BASE` in the landing page `script.js` to the Worker
origin, and deploys with their own Cloudflare credentials.

## What it does

- `POST /api/analyze` — body `{ "text": "..." }` (typed text or
  text-file content from the page). Enforces the 200-word minimum
  server-side; under it, returns 422 with
  "we need more context. Please provide a bigger sample." and stores
  nothing. On success, stores the submission and returns the
  analysis (summary + seven sections), the copy-paste export, a
  submission ID, and a one-time-shown retrieval token.
- `GET /api/submissions/:id` — header `X-Retrieval-Token`. Returns
  the original record, the analysis, and the export.
- `DELETE /api/submissions/:id` — same header. Deletes the row.
- `GET /api/health`.

The engine (`src/engine.js`) is a JavaScript port of the Python
engine, kept honest by golden parity tests against Python output
(`test/parity.test.mjs`, regenerate with `test/make_golden.py`).
Rule-based and template-driven — not a language model, not AI. No
credibility score, no lie/danger/mental-illness/trustworthiness
classification. Inferred is labelled inferred, unknown stays
unknown, crisis material carries 988/911 in the analysis and in
the export.

## Data and privacy

- Stored per submission: original record (including text), word
  count, tier, engine version, timestamps. Analysis and export are
  recomputed deterministically on retrieval, not stored — the
  sensitive text exists in D1 exactly once.
- Ownership is the retrieval token: 256-bit random, shown once,
  only its SHA-256 hash stored. Wrong/absent token and unknown ID
  return the identical 404 — no existence oracle. Lose the token,
  lose access; there is no account and no recovery.
- Retention: `RETENTION_DAYS` in `wrangler.toml` (default 30,
  pending the owner's final decision). Expired submissions are
  deleted on access and by a daily scheduled cleanup. Owners can
  delete anytime with their token.
- Submitted text is never logged. Rate limiting (30/hour per
  client, all API routes) stores only an HMAC of the client
  address keyed by the `RATE_LIMIT_SECRET` server secret. It is
  abuse friction, not a hard limit: shared addresses share quota
  and address rotation bypasses it.
- No semantic retrieval or embeddings over stored submissions.
  Retrieval means the owner getting their own data back, plus
  copy-paste export. Deferred by the owner's decision.

## Deploy (owner steps)

1. Cloudflare account with Workers and D1 enabled.
2. `wrangler d1 create cognitive-stylometry-lab`, put the returned
   `database_id` into `wrangler.toml`.
3. `wrangler d1 migrations apply cognitive-stylometry-lab --remote`
4. `wrangler secret put RATE_LIMIT_SECRET` (any long random value).
5. `wrangler deploy`
6. Set `API_BASE` in `../script.js` to the Worker origin, remove or
   reword the hero "Demo only" pill and illustrative-score labelling
   so they don't contradict a live backend, and push. Confirm the
   live page analyzes, retrieves, exports, and deletes before
   calling it live.

## Tests

```sh
node --test test/api.test.mjs test/parity.test.mjs
```

API tests run against an in-memory D1 stand-in: under-200 rejection
stores nothing, retrieval with/without token, uniform 404, delete,
expiry, malformed input, crisis support markers.
