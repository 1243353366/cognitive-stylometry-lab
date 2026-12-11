// Tests for the static page: it must work with no server at all.
//
// The page is served by GitHub Pages, which runs no code. Analysis
// therefore happens in the browser, using worker/src/engine.js as a
// plain ES module. These tests hold that arrangement together: the
// engine must stay importable by a browser, the page must not reach
// for a backend that no longer exists, and the pipeline the page runs
// must still produce the documented output.
//
// Run with: node --test test/*.mjs worker/test/*.mjs

import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { parseRecord, explain, renderText } from '../worker/src/engine.js';

const root = new URL('../', import.meta.url);
const read = (file) => readFileSync(new URL(file, root), 'utf8');

const indexHtml = read('index.html');
const scriptJs = read('script.js');
const engineJs = read('worker/src/engine.js');

// A 250-word first-person account, long enough to clear the gate and
// plain enough to classify as a narrative rather than a policy.
const SAMPLE = [
  'I arrived at the office just after seven and the lights were already on.',
  'Nobody was at the front desk, which I remember thinking was strange for a Tuesday.',
  'I walked past the meeting room and saw the door was open, so I looked in and the projector was running with nothing on it.',
  'I told myself it was probably left on overnight by the cleaning crew, because that had happened before in March.',
  'I went to my desk, put my bag down, and started the usual checks on the backup queue.',
  'At about seven forty I heard the side door close and then footsteps on the stairs, and I assumed it was Dana arriving early.',
  'When I looked up, nobody came around the corner, and the footsteps stopped.',
  'I got up and walked to the stairwell and called out, but there was no answer, so I went back to my desk and wrote down the time.',
  'Later that morning I told Dana what I had heard and she said she had come in through the front door at eight.',
  'I do not know what I heard, and I am not going to pretend I do.',
  'What I can say is that the door was open, the projector was on, and I wrote the time down before I spoke to anyone.',
].join(' ');

const words = (text) => text.split(/\s+/).filter(Boolean).length;

// --- the engine must be usable by a browser -------------------------

test('the engine has no imports, so a browser can load it directly', () => {
  const imports = engineJs.match(/^\s*import\s.+$/gm) || [];
  assert.deepEqual(imports, [], 'a bare or relative import would need a bundler');
});

test('the engine uses no Node-only or Worker-only globals', () => {
  // The analysis path is pure. If any of these appear, the page breaks
  // at analysis time with no build step to catch it.
  for (const forbidden of [
    /\brequire\s*\(/,
    /\bprocess\./,
    /\bBuffer\b/,
    /from\s+['"]node:/,
    /\b__dirname\b/,
    /\bcrypto\.subtle\b/,
    /\bD1Database\b/,
  ]) {
    assert.equal(
      forbidden.test(engineJs),
      false,
      `engine.js matches ${forbidden}`,
    );
  }
});

test('the page loads the engine from a relative path', () => {
  assert.match(scriptJs, /import\(ENGINE_PATH\)/);
  assert.match(scriptJs, /const ENGINE_PATH = '\.\/worker\/src\/engine\.js';/);
});

// --- the page must not reach for a dead backend ---------------------

test('the page makes no network call and names no backend host', () => {
  assert.equal(/workers\.dev/.test(scriptJs), false);
  assert.equal(/workers\.dev/.test(indexHtml), false);
  assert.equal(/\bfetch\s*\(/.test(scriptJs), false, 'no fetch in local mode');
  assert.equal(/API_BASE/.test(scriptJs), false);
});

test('the page promises no storage, so it must not show token controls', () => {
  for (const stale of [
    'submissionId',
    'retrievalToken',
    'retrieveId',
    'retrieveToken',
    'retrieveBtn',
    'deleteSubmissionBtn',
    'expiryNote',
  ]) {
    assert.equal(
      indexHtml.includes(stale),
      false,
      `index.html still has ${stale}, which needs a server`,
    );
  }
  assert.equal(/30 days/.test(indexHtml), false, 'no retention window exists');
  assert.equal(/30 days/.test(scriptJs), false);
});

test('the page says where analysis happens and what leaves the machine', () => {
  assert.match(indexHtml, /Analysis runs in your browser/);
  assert.match(indexHtml, /not uploaded to a server and not logged/);
  assert.match(scriptJs, /nothing was uploaded and no IP address was collected/i);
  assert.match(indexHtml, /No IP addresses/);
  assert.match(indexHtml, /USAGE COOKIE/);
  assert.match(indexHtml, /aggregate usage counts only/);
  assert.ok(scriptJs.includes("import('./usage.js')"));
});

// --- the local pipeline produces the documented output --------------

test('a pasted sample analyzes end to end with no server', () => {
  assert.ok(words(SAMPLE) >= 200, 'fixture must clear the 200-word gate');
  const ingested = parseRecord(
    {
      screenshot_id: 'local-test',
      supplied_by: 'the person using this page',
      source_claim: 'pasted text, supplied directly; not verified',
      transcription: SAMPLE,
    },
    { enforceMinimum: false },
  );
  const text = renderText(explain(ingested));
  for (const section of [
    'Original statement',
    'Action structure',
    'Information source',
    'Evidence',
    'Narrative changes',
    'Uncertainty',
    'Next steps',
  ]) {
    assert.ok(text.includes(section), `export is missing ${section}`);
  }
  assert.ok(text.includes('Document genre (layer 0)'), 'layer 0 must be in the export');
  assert.ok(text.startsWith('Record local-test'), 'export header names the record');
});

test('the page and the engine agree on the 200-word message', () => {
  // Both gate the same sample. Two different messages would mean the
  // page and the engine disagree about what counts as too short.
  const engineMessage = /SAMPLE_TOO_SHORT_MESSAGE =([\s\S]*?);\n/.exec(engineJs);
  assert.ok(engineMessage, 'engine constant not found');
  const pageMessage = /const SAMPLE_TOO_SHORT_MESSAGE =([\s\S]*?);\n/.exec(scriptJs);
  assert.ok(pageMessage, 'page constant not found');
  const normalize = (text) => text.replace(/['"`]/g, '').replace(/\s+/g, ' ').trim();
  assert.equal(normalize(pageMessage[1]), normalize(engineMessage[1]));
});

test('canary tag is disclosed boldly before use, local profile opt-in', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  const script = readFileSync(new URL('../script.js', import.meta.url), 'utf8');
  assert.match(html, /DISCLOSED CANARY TAG \+ USAGE COOKIE/);
  assert.match(html, /never a person/);
  assert.match(html, /id="localProfileOptIn"/);
  assert.match(html, /id="clearLocalProfileBtn"/);
  assert.ok(html.indexOf('canary-badge') < html.indexOf('id="analyzeBtn"'));
  assert.match(script, /CANARY-/);
  assert.doesNotMatch(script, /fetch\(|sendBeacon|XMLHttpRequest/);
});

test('accessibility floor: named canary, hidden decoration, focus, targets', () => {
  const styles = read('styles.css');
  // A named generic div is ignored by assistive tech; role="note"
  // makes the disclosure label real.
  assert.match(indexHtml, /class="canary-badge" role="note" aria-label=/);
  // Decorative feature glyphs must not be announced.
  assert.equal((indexHtml.match(/class="icon" aria-hidden="true"/g) || []).length, 4);
  // Skip link present and first; targets and focus stay at the floor.
  assert.match(indexHtml, /<a class="skip-link" href="#main">/);
  assert.match(styles, /\.nav a \{[^}]*min-width: 2\.75rem;[^}]*min-height: 2\.75rem;/s);
  assert.match(styles, /\.btn \{[^}]*min-height: 2\.75rem;/s);
  assert.match(styles, /@media \(prefers-reduced-motion: reduce\)/);
  // Focus outline on the light canary badge was 1.50:1 in --primary;
  // the badge overrides it, and restores it in dark scheme.
  assert.match(styles, /\.canary-badge :focus-visible \{ outline-color: #7a5c00; \}/);
  // Sticky header near-opaque so nav text keeps contrast over the
  // light canary badge scrolling underneath (3.28:1 at 65%).
  assert.match(styles, /\.site-header \{[^}]*background: rgb\(7 17 29 \/ 92%\);/s);
  // Inline prose links underlined, placeholder coloured explicitly,
  // dropzone anchors its absolutely-positioned file input.
  assert.match(styles, /\.section-head p a,[^}]*text-decoration: underline;/s);
  assert.match(styles, /textarea::placeholder \{\s*color: var\(--muted\);/);
  assert.match(styles, /\.dropzone \{\s*position: relative;/);
});
