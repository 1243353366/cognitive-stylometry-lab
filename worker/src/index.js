// Cloudflare Worker backend: analyze, store for owner retrieval,
// export, delete.
//
// Privacy shape, stated plainly:
// - Submissions are stored in D1 so the owner can retrieve them.
// - Ownership is a per-submission retrieval token (256-bit random),
//   shown once at submission. Only its SHA-256 hash is stored.
// - Wrong/absent token and unknown id return the identical 404:
//   no existence oracle, no enumerable access to others' data.
// - Lose the token, lose access. Anonymous submission has no
//   identity to recover against; the UI says so.
// - Retention is RETENTION_DAYS (default 30, pending owner's final
//   decision); expired submissions are deleted lazily on access
//   and by the scheduled cleanup. Owners can delete anytime.
// - Submitted text is never logged. Rate limiting stores only a
//   hash of the client address.
// - No semantic retrieval / embeddings over stored submissions.

import {
  MIN_SAMPLE_WORDS,
  SAMPLE_TOO_SHORT_MESSAGE,
  countWords,
  explain,
  parseRecord,
  renderText,
} from './engine.js';
import { ASSETS } from './assets.js';

const MAX_BODY_BYTES = 200_000;
const MAX_WORDS = 50_000;
const RATE_LIMIT_PER_HOUR = 30;
export const ENGINE_VERSION = '1';

const encoder = new TextEncoder();

async function sha256Hex(text) {
  const digest = await crypto.subtle.digest('SHA-256', encoder.encode(text));
  return [...new Uint8Array(digest)]
    .map((byte) => byte.toString(16).padStart(2, '0'))
    .join('');
}

function randomToken() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replaceAll('=', '');
}

function corsHeaders(request, env) {
  const origin = request.headers.get('Origin') || '';
  const allowed = (env.ALLOWED_ORIGINS ||
    'https://1243353366.github.io')
    .split(',')
    .map((value) => value.trim());
  const headers = {
    'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, X-Retrieval-Token',
    Vary: 'Origin',
  };
  if (allowed.includes(origin)) {
    headers['Access-Control-Allow-Origin'] = origin;
  }
  return headers;
}

function json(request, env, status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
      ...corsHeaders(request, env),
    },
  });
}

// Identical body for unknown id, wrong token, absent token, and
// expired submission: retrieval leaks nothing about existence.
const notFound = (request, env) =>
  json(request, env, 404, { error: 'not found' });

async function hmacHex(secret, text) {
  const key = await crypto.subtle.importKey(
    'raw',
    encoder.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const signature = await crypto.subtle.sign('HMAC', key, encoder.encode(text));
  return [...new Uint8Array(signature)]
    .map((byte) => byte.toString(16).padStart(2, '0'))
    .join('');
}

async function rateLimited(request, env) {
  const address =
    request.headers.get('CF-Connecting-IP') || 'unknown-client';
  // HMAC with a server secret: an unsalted hash of an IPv4 address
  // is trivially enumerable if the table leaks. Deploy must set
  // RATE_LIMIT_SECRET (wrangler secret put); the fallback only
  // covers local tests.
  const clientHash = await hmacHex(
    env.RATE_LIMIT_SECRET || 'local-test-only',
    address,
  );
  const windowStart = new Date();
  windowStart.setMinutes(0, 0, 0);
  const windowKey = windowStart.toISOString();
  const row = await env.DB.prepare(
    'SELECT request_count FROM rate_limits WHERE client_hash = ? AND window_start = ?',
  )
    .bind(clientHash, windowKey)
    .first();
  const count = row ? row.request_count : 0;
  if (count >= RATE_LIMIT_PER_HOUR) return true;
  await env.DB.prepare(
    'INSERT INTO rate_limits (client_hash, window_start, request_count) VALUES (?, ?, 1) ' +
      'ON CONFLICT (client_hash, window_start) DO UPDATE SET request_count = request_count + 1',
  )
    .bind(clientHash, windowKey)
    .run();
  return false;
}

function buildExport(record, ingested, analysis) {
  return [
    'Original submitted text:',
    record.transcription,
    '',
    `Word count: ${ingested.word_count}`,
    `Best-evidence tier: ${ingested.best_evidence.tier} — ${ingested.best_evidence.tier_label}`,
    '',
    renderText(analysis).trimEnd(),
    '',
  ].join('\n');
}

async function analyze(request, env) {
  const contentType = request.headers.get('Content-Type') || '';
  if (!contentType.includes('application/json')) {
    return json(request, env, 415, { error: 'Content-Type must be application/json' });
  }
  const declaredLength = Number(request.headers.get('Content-Length') || 0);
  if (declaredLength > MAX_BODY_BYTES) {
    return json(request, env, 413, { error: 'submission too large' });
  }
  const raw = await request.text();
  if (encoder.encode(raw).length > MAX_BODY_BYTES) {
    return json(request, env, 413, { error: 'submission too large' });
  }
  let body;
  try {
    body = JSON.parse(raw);
  } catch {
    return json(request, env, 400, { error: 'request body must be JSON' });
  }
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return json(request, env, 400, { error: 'request body must be an object' });
  }
  const text = body.text ?? body.transcription;
  if (typeof text !== 'string') {
    return json(request, env, 400, { error: 'text is required' });
  }
  const words = countWords(text);
  if (words < MIN_SAMPLE_WORDS) {
    // Under-minimum submissions store nothing retrievable.
    return json(request, env, 422, { error: SAMPLE_TOO_SHORT_MESSAGE });
  }
  if (words > MAX_WORDS) {
    return json(request, env, 413, { error: 'submission too large' });
  }
  const id = crypto.randomUUID();
  // Client-supplied identity metadata is not accepted or stored;
  // the frontend never sends it and it would only widen the
  // personal-data surface.
  const record = {
    screenshot_id: id,
    supplied_by: null,
    source_claim: 'typed or uploaded text',
    transcription: text,
  };
  let ingested;
  let analysis;
  try {
    ingested = parseRecord(record);
    analysis = explain(ingested);
  } catch (error) {
    return json(request, env, 422, { error: error.message });
  }
  const exportText = buildExport(record, ingested, analysis);
  const token = randomToken();
  const tokenHash = await sha256Hex(token);
  const retentionDays = Number(env.RETENTION_DAYS ?? 30);
  if (!Number.isFinite(retentionDays) || retentionDays <= 0) {
    return json(request, env, 500, { error: 'server retention misconfigured' });
  }
  const now = new Date();
  const expires = new Date(now.getTime() + retentionDays * 86_400_000);
  // Storage minimized: only the original record is kept. Analysis
  // and export are recomputed deterministically on retrieval.
  await env.DB.prepare(
    'INSERT INTO submissions (id, token_hash, created_at, expires_at, word_count, tier, engine_version, record_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
  )
    .bind(
      id,
      tokenHash,
      now.toISOString(),
      expires.toISOString(),
      ingested.word_count,
      ingested.best_evidence.tier,
      ENGINE_VERSION,
      JSON.stringify(record),
    )
    .run();
  return json(request, env, 201, {
    id,
    retrieval_token: token,
    expires_at: expires.toISOString(),
    word_count: ingested.word_count,
    analysis,
    export_text: exportText,
  });
}

async function authorizedRow(request, env, id) {
  const token = request.headers.get('X-Retrieval-Token') || '';
  if (!token) return null;
  const row = await env.DB.prepare(
    'SELECT * FROM submissions WHERE id = ? AND token_hash = ?',
  )
    .bind(id, await sha256Hex(token))
    .first();
  if (!row) return null;
  if (new Date(row.expires_at).getTime() <= Date.now()) {
    await env.DB.prepare('DELETE FROM submissions WHERE id = ?')
      .bind(id)
      .run();
    return null;
  }
  return row;
}

async function retrieve(request, env, id) {
  const row = await authorizedRow(request, env, id);
  if (!row) return notFound(request, env);
  const record = JSON.parse(row.record_json);
  const ingested = parseRecord(record);
  const analysis = explain(ingested);
  return json(request, env, 200, {
    id: row.id,
    created_at: row.created_at,
    expires_at: row.expires_at,
    word_count: row.word_count,
    engine_version: row.engine_version,
    record,
    analysis,
    export_text: buildExport(record, ingested, analysis),
  });
}

async function remove(request, env, id) {
  const row = await authorizedRow(request, env, id);
  if (!row) return notFound(request, env);
  await env.DB.prepare('DELETE FROM submissions WHERE id = ?').bind(id).run();
  return json(request, env, 200, { deleted: true });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS' && url.pathname.startsWith('/api/')) {
      return new Response(null, {
        status: 204,
        headers: corsHeaders(request, env),
      });
    }
    if (!url.pathname.startsWith('/api/')) {
      const asset = ASSETS[url.pathname];
      if (asset && (request.method === 'GET' || request.method === 'HEAD')) {
        return new Response(
          request.method === 'HEAD' ? null : asset.content,
          {
            headers: {
              'Content-Type': asset.type,
              'Cache-Control': 'public, max-age=300',
              'X-Content-Type-Options': 'nosniff',
              'Referrer-Policy': 'no-referrer',
            },
          },
        );
      }
      return notFound(request, env);
    }
    if (await rateLimited(request, env)) {
      return json(request, env, 429, { error: 'too many requests; try later' });
    }
    if (url.pathname === '/api/health' && request.method === 'GET') {
      try {
        await env.DB.prepare('SELECT 1 AS ok').first();
      } catch {
        return json(request, env, 503, { ok: false });
      }
      return json(request, env, 200, { ok: true });
    }
    if (url.pathname === '/api/analyze' && request.method === 'POST') {
      return analyze(request, env);
    }
    const match = url.pathname.match(/^\/api\/submissions\/([0-9a-f-]{36})$/);
    if (match && request.method === 'GET') return retrieve(request, env, match[1]);
    if (match && request.method === 'DELETE') return remove(request, env, match[1]);
    return notFound(request, env);
  },

  async scheduled(_event, env) {
    await env.DB.prepare('DELETE FROM submissions WHERE expires_at <= ?')
      .bind(new Date().toISOString())
      .run();
    const cutoff = new Date(Date.now() - 86_400_000).toISOString();
    await env.DB.prepare('DELETE FROM rate_limits WHERE window_start <= ?')
      .bind(cutoff)
      .run();
  },
};
