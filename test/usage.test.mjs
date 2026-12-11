// Tests for the disclosed usage-count cookie (usage.js).
//
// The contract: aggregate counts only, session-scoped, first-party,
// no IP address, no text, no identifier, no fingerprinting signals,
// one-click clear, and fail-open when cookies are blocked.

import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  USAGE_COOKIE_NAME,
  parseUsageCookie,
  serializeUsage,
  usageCookieAttributes,
  readUsage,
  recordScan,
  recordCopy,
  clearUsage,
  formatUsage,
} from '../usage.js';

const LOC = { pathname: '/cognitive-stylometry-lab/', protocol: 'https:' };

// Minimal document.cookie jar: stores name=value, honors Max-Age=0.
const makeJar = () => {
  const jar = new Map();
  const writes = [];
  return {
    writes,
    get cookie() {
      return [...jar.entries()].map(([k, v]) => `${k}=${v}`).join('; ');
    },
    set cookie(raw) {
      writes.push(raw);
      const [pair, ...attrs] = raw.split(';').map((s) => s.trim());
      const eq = pair.indexOf('=');
      const name = pair.slice(0, eq);
      const value = pair.slice(eq + 1);
      if (attrs.some((a) => /^Max-Age=0$/i.test(a))) jar.delete(name);
      else jar.set(name, value);
    },
  };
};

// Cookies blocked: writes silently do nothing, reads return ''.
const blockedDoc = {
  get cookie() {
    return '';
  },
  set cookie(_raw) {},
};

test('scan and copy counts increment and persist in the cookie', () => {
  const doc = makeJar();
  assert.equal(readUsage(doc), null);
  let usage = recordScan(doc, 'narrative', LOC);
  assert.equal(usage.scans, 1);
  assert.equal(usage.genres.narrative, 1);
  usage = recordScan(doc, 'policy', LOC);
  usage = recordScan(doc, 'narrative', LOC);
  assert.equal(usage.scans, 3);
  assert.deepEqual(usage.genres, { narrative: 2, policy: 1 });
  usage = recordCopy(doc, LOC);
  assert.equal(usage.copies, 1);
  assert.equal(usage.scans, 3, 'copy must not reset scan counts');
  assert.deepEqual(readUsage(doc), usage);
});

test('cookie is session-scoped, path-scoped, SameSite=Strict, Secure on HTTPS', () => {
  const doc = makeJar();
  recordScan(doc, 'narrative', LOC);
  const raw = doc.writes.at(-1);
  assert.ok(raw.startsWith(`${USAGE_COOKIE_NAME}=`));
  assert.match(raw, /Path=\/cognitive-stylometry-lab\//);
  assert.match(raw, /SameSite=Strict/);
  assert.match(raw, /Secure/);
  assert.doesNotMatch(raw, /Max-Age|Expires/i, 'session cookie only');
  assert.doesNotMatch(raw, /Domain=/i, 'first-party, host-only');
  const http = usageCookieAttributes({
    pathname: '/index.html',
    protocol: 'http:',
  });
  assert.match(http, /Path=\//);
  assert.doesNotMatch(http, /Secure/);
  // A crafted path cannot inject cookie attributes via ';' or spaces.
  const crafted = usageCookieAttributes({
    pathname: '/x y/; Domain=evil.example/index.html',
    protocol: 'https:',
  });
  assert.doesNotMatch(crafted, /;\s*Domain=/);
  assert.equal(crafted.split(';').length, 4, 'only Path/SameSite/Secure');
  assert.match(crafted, /SameSite=Strict/);
});

test('no text, identifier, or fingerprint data can enter the cookie', () => {
  const doc = makeJar();
  // A genre value outside the allowlist (e.g. smuggled text) is
  // bucketed, never stored verbatim.
  const usage = recordScan(doc, 'secret sample text CANARY-abc', LOC);
  assert.deepEqual(usage.genres, { unclassified: 1 });
  const raw = decodeURIComponent(doc.cookie);
  assert.doesNotMatch(raw, /secret|CANARY/);
  const parsed = JSON.parse(raw.slice(raw.indexOf('=') + 1));
  assert.deepEqual(Object.keys(parsed).sort(), [
    'copies',
    'genres',
    'scans',
    'v',
  ]);
  // Tampered/foreign fields are dropped on read.
  const tampered =
    `${USAGE_COOKIE_NAME}=` +
    encodeURIComponent(
      JSON.stringify({
        scans: 2,
        copies: 1,
        genres: { narrative: 2, evil: 99 },
        ip: '203.0.113.7',
        text: 'leak',
        ua: 'fingerprint',
      }),
    );
  assert.deepEqual(parseUsageCookie(tampered), {
    v: 1,
    scans: 2,
    copies: 1,
    genres: { narrative: 2 },
  });
  assert.equal(parseUsageCookie('other=1'), null);
  assert.equal(parseUsageCookie(`${USAGE_COOKIE_NAME}=not-json`), null);
  assert.equal(parseUsageCookie(''), null);
  assert.equal(parseUsageCookie(undefined), null);
});

test('counts are sanitized and capped', () => {
  const usage = parseUsageCookie(
    `${USAGE_COOKIE_NAME}=` +
      encodeURIComponent(
        JSON.stringify({ scans: -5, copies: 1e12, genres: { policy: 'x' } }),
      ),
  );
  assert.equal(usage.scans, 0);
  assert.equal(usage.copies, 1000000);
  assert.deepEqual(usage.genres, {});
  assert.match(serializeUsage(null), /%7B/);
});

test('one-click clear removes the cookie and verifies absence', () => {
  const doc = makeJar();
  recordScan(doc, 'research', LOC);
  assert.ok(readUsage(doc));
  assert.equal(clearUsage(doc, LOC), true);
  assert.equal(readUsage(doc), null);
  assert.match(doc.writes.at(-1), /Max-Age=0/);
  assert.match(doc.writes.at(-1), /Path=\/cognitive-stylometry-lab\//);
  // Clearing again is a verified no-op, not an error.
  assert.equal(clearUsage(doc, LOC), true);
});

test('blocked cookies fail open: null counts, no throw', () => {
  assert.equal(recordScan(blockedDoc, 'narrative', LOC), null);
  assert.equal(recordCopy(blockedDoc, LOC), null);
  assert.equal(readUsage(blockedDoc), null);
  assert.equal(formatUsage(null), null);
  const throwing = {
    get cookie() {
      throw new Error('blocked');
    },
    set cookie(_raw) {
      throw new Error('blocked');
    },
  };
  assert.equal(recordScan(throwing, 'narrative', LOC), null);
  assert.equal(clearUsage(throwing, LOC), false);
});

test('stale cookie does not pass as a write when writes become blocked', () => {
  // Regression: read-back verification once compared only scans, so
  // recordCopy (copies-only change) reported success against a stale
  // cookie when writes were blocked after the cookie already existed.
  const jar = makeJar();
  recordScan(jar, 'narrative', LOC);
  const existing = jar.cookie;
  const writeBlocked = {
    get cookie() {
      return existing;
    },
    set cookie(_raw) {},
  };
  assert.equal(recordCopy(writeBlocked, LOC), null);
  assert.equal(recordScan(writeBlocked, 'policy', LOC), null);
});

test('export line documents counts and the no-IP refusal', () => {
  const doc = makeJar();
  recordScan(doc, 'testimony', LOC);
  const line = formatUsage(readUsage(doc));
  assert.match(line, /Usage counts \(disclosed session cookie/);
  assert.match(line, /no IP address, no text, no identifier/);
  assert.match(line, /1 scan\(s\)/);
  assert.match(line, /testimony 1/);
});

test('usage module collects no IP or fingerprint signals and makes no network call', () => {
  // Strip comments: the header names the refused signals in prose.
  const src = readFileSync(new URL('../usage.js', import.meta.url), 'utf8')
    .replace(/^\/\/.*$/gm, '');
  for (const forbidden of [
    /fetch\s*\(/,
    /sendBeacon/,
    /XMLHttpRequest/,
    /navigator\./,
    /screen\./,
    /userAgent/,
    /canvas/i,
    /getTimezoneOffset|timeZone/,
    /\bip\b.*=|remoteAddress/i,
  ]) {
    assert.doesNotMatch(src, forbidden, `usage.js matches ${forbidden}`);
  }
});
