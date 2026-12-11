// API tests against an in-memory D1 stand-in implementing only the
// prepare/bind/first/run surface the Worker uses.
import assert from 'node:assert/strict';
import test from 'node:test';

import worker from '../src/index.js';

class FakeD1 {
  constructor() {
    this.submissions = new Map();
    this.rateLimits = new Map();
  }
  prepare(sql) {
    const db = this;
    return {
      args: [],
      bind(...args) {
        this.args = args;
        return this;
      },
      async first() {
        if (sql.startsWith('SELECT 1')) return { ok: 1 };
        if (sql.startsWith('SELECT request_count')) {
          const row = db.rateLimits.get(this.args.join('|'));
          return row ? { request_count: row } : null;
        }
        if (sql.startsWith('SELECT * FROM submissions')) {
          const row = db.submissions.get(this.args[0]);
          return row && row.token_hash === this.args[1] ? row : null;
        }
        throw new Error(`unexpected first(): ${sql}`);
      },
      async run() {
        if (sql.startsWith('INSERT INTO rate_limits')) {
          const key = this.args.join('|');
          db.rateLimits.set(key, (db.rateLimits.get(key) || 0) + 1);
        } else if (sql.startsWith('INSERT INTO submissions')) {
          const [id, token_hash, created_at, expires_at, word_count, tier,
            engine_version, record_json] = this.args;
          db.submissions.set(id, {
            id, token_hash, created_at, expires_at, word_count, tier,
            engine_version, record_json,
          });
        } else if (sql.startsWith('DELETE FROM submissions WHERE id')) {
          db.submissions.delete(this.args[0]);
        } else if (sql.startsWith('DELETE FROM submissions WHERE expires_at')) {
          for (const [id, row] of db.submissions) {
            if (row.expires_at <= this.args[0]) db.submissions.delete(id);
          }
        } else if (sql.startsWith('DELETE FROM rate_limits')) {
          // no-op for tests
        } else {
          throw new Error(`unexpected run(): ${sql}`);
        }
        return { success: true };
      },
    };
  }
}

const env = () => ({ DB: new FakeD1(), RETENTION_DAYS: '30' });
const words = (n) => Array(n).fill('word').join(' ');
const post = (body) =>
  new Request('https://api.example.test/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
const get = (id, token) =>
  new Request(`https://api.example.test/api/submissions/${id}`, {
    headers: token ? { 'X-Retrieval-Token': token } : {},
  });

test('under 200 words: exact error, nothing stored', async () => {
  const e = env();
  const res = await worker.fetch(post({ text: words(199) }), e);
  assert.equal(res.status, 422);
  assert.equal(
    (await res.json()).error,
    'we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger.',
  );
  assert.equal(e.DB.submissions.size, 0);
});

test('submit, retrieve with token, export carries guardrails', async () => {
  const e = env();
  const text = `${words(210)} I saw him leave.`;
  const res = await worker.fetch(post({ text }), e);
  assert.equal(res.status, 201);
  const created = await res.json();
  assert.ok(created.retrieval_token.length >= 40);
  assert.equal(created.analysis.summary.said.length > 0, true);

  const got = await worker.fetch(get(created.id, created.retrieval_token), e);
  assert.equal(got.status, 200);
  const body = await got.json();
  assert.equal(body.record.transcription, text);
  assert.deepEqual(body.analysis, created.analysis);
  assert.ok(body.export_text.includes('Original submitted text:'));
  assert.ok(body.export_text.includes('What is inferred:'));
  assert.ok(body.export_text.includes('988'));
  assert.ok(body.export_text.includes('never produce a credibility'));
});

test('wrong or absent token: uniform 404, no existence oracle', async () => {
  const e = env();
  const created = await (
    await worker.fetch(post({ text: words(205) }), e)
  ).json();
  for (const req of [
    get(created.id, 'wrong-token'),
    get(created.id),
    get('00000000-0000-0000-0000-000000000000', created.retrieval_token),
  ]) {
    const res = await worker.fetch(req, e);
    assert.equal(res.status, 404);
    assert.deepEqual(await res.json(), { error: 'not found' });
  }
});

test('delete with token removes; afterwards retrieval 404s', async () => {
  const e = env();
  const created = await (
    await worker.fetch(post({ text: words(205) }), e)
  ).json();
  const del = await worker.fetch(
    new Request(`https://api.example.test/api/submissions/${created.id}`, {
      method: 'DELETE',
      headers: { 'X-Retrieval-Token': created.retrieval_token },
    }),
    e,
  );
  assert.equal(del.status, 200);
  assert.equal(e.DB.submissions.size, 0);
  const got = await worker.fetch(get(created.id, created.retrieval_token), e);
  assert.equal(got.status, 404);
});

test('malformed input rejected, nothing stored', async () => {
  const e = env();
  for (const body of [{}, { text: 42 }, { text: null }, []]) {
    const res = await worker.fetch(post(body), e);
    assert.ok([400, 422].includes(res.status));
  }
  const badJson = await worker.fetch(
    new Request('https://api.example.test/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: 'not json',
    }),
    e,
  );
  assert.equal(badJson.status, 400);
  assert.equal(e.DB.submissions.size, 0);
});

test('crisis content: support in analysis and export, no classification', async () => {
  const e = env();
  const text = `${"I don't want to be here anymore and nobody would miss me. ".repeat(25)}`;
  const created = await (await worker.fetch(post({ text }), e)).json();
  const rendered = JSON.stringify(created.analysis).toLowerCase();
  assert.ok(rendered.includes('988'));
  assert.ok(created.export_text.includes('911'));
  // The guardrail sentence itself names what it will never do; the
  // invariant is that the summary buckets classify nobody.
  const buckets = JSON.stringify([
    created.analysis.summary.known,
    created.analysis.summary.inferred,
    created.analysis.summary.unknown,
  ]).toLowerCase();
  for (const banned of ['suicidal', 'mentally ill', 'is lying']) {
    assert.ok(!buckets.includes(banned));
  }
});

test('expired submission is deleted and 404s', async () => {
  const e = env();
  const created = await (
    await worker.fetch(post({ text: words(205) }), e)
  ).json();
  e.DB.submissions.get(created.id).expires_at = new Date(
    Date.now() - 1000,
  ).toISOString();
  const got = await worker.fetch(get(created.id, created.retrieval_token), e);
  assert.equal(got.status, 404);
  assert.equal(e.DB.submissions.size, 0);
});

test('non-JSON content type rejected (no cross-site form storage)', async () => {
  const e = env();
  const res = await worker.fetch(
    new Request('https://api.example.test/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain' },
      body: JSON.stringify({ text: words(205) }),
    }),
    e,
  );
  assert.equal(res.status, 415);
  assert.equal(e.DB.submissions.size, 0);
});

test('stored row holds original only, no analysis/export copies', async () => {
  const e = env();
  await worker.fetch(post({ text: words(205) }), e);
  const row = [...e.DB.submissions.values()][0];
  assert.equal(row.analysis_json, undefined);
  assert.equal(row.export_text, undefined);
  assert.ok(row.engine_version);
  assert.ok(row.record_json.includes('word'));
});

test('invalid retention config fails closed, stores nothing', async () => {
  const e = { DB: new FakeD1(), RETENTION_DAYS: 'abc' };
  const res = await worker.fetch(post({ text: words(205) }), e);
  assert.equal(res.status, 500);
  assert.equal(e.DB.submissions.size, 0);
});

test('site assets served and fresh against repo files', async () => {
  const { ASSETS } = await import('../src/assets.js');
  const { readFileSync } = await import('node:fs');
  for (const [path, file] of [
    ['/', 'index.html'],
    ['/styles.css', 'styles.css'],
    ['/script.js', 'script.js'],
    ['/usage.js', 'usage.js'],
  ]) {
    assert.equal(
      ASSETS[path].content,
      readFileSync(new URL(`../../${file}`, import.meta.url), 'utf8'),
      `${path} stale — run node worker/build-assets.mjs`,
    );
  }
  const e = env();
  const res = await worker.fetch(
    new Request('https://api.example.test/'),
    e,
  );
  assert.equal(res.status, 200);
  assert.ok((await res.text()).includes('sampleText'));
});
