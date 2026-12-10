# Changelog

Dated entries. Findings from the review that ran with the change are fixed in
the same entry, because a review that leaves the defect in place is a report,
not a fix.

## 2026-12-10 — Analysis moves into the browser; no backend at all

The Cloudflare account was deleted, taking the Worker and its D1 database
with it. Rather than redeploy, the page now runs the engine itself. GitHub
Pages serves static files, and the engine is already a dependency-free ES
module, so nothing needs bundling or building.

### Changed

- `script.js` imports `worker/src/engine.js` lazily on the first analysis and
  runs `parseRecord` / `explain` / `renderText` in the page. No `fetch`, no
  `API_BASE`, no backend host anywhere in the page.
- The intake copy now says what is true: the sample is analyzed on the
  machine it was typed on, never uploaded, never stored, and there is no
  token because there is nothing to retrieve.
- The results box keeps the export and the copy button; the submission ID,
  retrieval token, expiry note, delete button, and the "retrieve a previous
  submission" form are gone, because a page with no storage cannot honestly
  offer them.
- `worker/` is now documented as an optional server deployment, not the live
  one. `ALLOWED_ORIGINS` drops the deleted subdomain. `build-assets.mjs` adds
  the engine module to the Worker's asset map so that copy still works if
  anyone deploys it.

### Fixed

- **The export header said `Screenshot <id>` for pasted text.** With the page
  now taking pasted text as its main input, that line was wrong at the top of
  every result. Both engines emit `Record <id>`; the two Python tests that
  asserted the old wording were updated.
- **The pre-commit hook silently stopped running the genre tests.** It listed
  `api.test.mjs` and `parity.test.mjs` by name, so the nine genre tests added
  in the previous entry never ran in the gate. Now a glob, plus a new
  `page-tests` hook.
- Dead CSS: `.token-line` and `.token-line code` styled elements that no longer
  exist. `.token-note` became `.privacy-note`, since there is no token.

### Added

- `test/page.test.mjs` (8 tests): the engine must have no imports and no
  Node-only globals, the page must make no network call and expose no token
  controls, the page and engine must agree on the 200-word message, and the
  local pipeline must still produce all seven sections plus layer 0.

### Verified

- End to end in headless Chrome against a local server: 221-word sample,
  Analyze clicked, status "Analysis complete. It ran in this browser", export
  15,454 characters with all seven sections and the layer-0 block, one
  outbound request in total (the Google Fonts stylesheet), engine module
  fetched from the same origin.

### Deliberately not changed

- The Google Fonts request. It is the page's only outbound call, it carries no
  sample text, and self-hosting the font is a separate change.
- `worker/` is not deleted. It is a working API with its own tests, and it is
  the only path to stored submissions with token retrieval if that is ever
  wanted again.

## 2026-12-10 — Layer 0: document genre, and the two counters that counted silence

### Added (layer 0)

- `corpus/scripts/document_genre.py`: layer 0 genre classification over eight
  genres and four families, surface form only, standard library only. Reports
  scores, a saturating confidence, block-level readings, and the gates that
  follow from the reading. Ported to `worker/src/engine.js` as
  `classifyGenre`, with parity enforced by `worker/test/parity.test.mjs`.
- `clause_mood: imperative` and `directive_verb: <verb>` annotation layers.
  Imperatives are actions; the annotator previously reported "no action verb
  observed" for "Revoke credentials."
- `structure: heading` annotation layer. A heading is not a sentence, so it is
  excluded from the agency, source, and fragmentation counters.
- Two new competing-explanation patterns: *directives* and *heading lines*.
- `docs/document-genre-layer.md`, and a layer-0 block in the plain-text export.
- Tests: `corpus/test_document_genre.py` (23), `screenshot/test_genre_gating.py`
  (21), `worker/test/genre.test.mjs` (11).

### Fixed (layer 0)

- **Agency omission was counting silence.** `both_sides` incremented
  `agency_blur` for every segment whose agency label was `unspecified`, which
  includes every imperative policy bullet and every heading. A 143-segment
  policy document reported "blurred or unclear agency" for almost all of it.
  Directive and heading segments are now gated out of that counter and reported
  as their own patterns instead. On the reflection-plus-policy sample used in
  the tests: 21 of 27 segments down to 6.
- **Source attribution was firing on documents that make no provenance claim.**
  Every segment printed "no source claim was observed", including policy
  bullets. Directive segments and directive-genre documents now say that source
  attribution does not apply, and why. Same sample: 27 of 27 down to 12, with
  the remaining 12 being the reflection sentences, where provenance genuinely
  does apply.
- **Fragmentation was counting bullet lists.** Any segment of five words or
  fewer was "short, fragmented", which includes "Do not delete logs." Directives
  and headings are excluded.
- **Action detection was too literal.** "Revoke credentials" now reads as a
  directive with the head verb `revoke`, and the action-structure section says
  so instead of reporting no action.

- **A missing gate switched analysis off silently.** `_gate` compared the
  stored gate to `"applied"`, so a record with a genre but no `gates` key — or
  an unrecognised gate value — suppressed the source and agency readings
  without saying so. Gates now fail open: only an explicit `"suppressed"`
  suppresses. Covered in both engines.
- **The summary still said "no source claim was observed" for a directive
  document**, which is the same false negative one layer up. It now says source
  attribution was not applied, and why.

### Deliberately not changed (layer 0)

- **No eighth stacked-profile layer.** Layer 0 gates the seven layers; it does
  not join them. `bridge/profile.py` still asserts exactly seven, and the
  README's "seven layers" claims stay true.
- **The seven public sections stay seven.** The genre read prints as a block
  before them, in the summary area, so the documented output contract holds.
- **No change to the 200-word minimum, the guardrail, or the four buckets.**
- **No calibration claim for genre.** The weights are hand-set. The only
  calibrated number in the project remains source attribution at 0.650 on
  synthetic samples.

### Known gaps

- Narrative and testimony are separated only by reported speech and sequence
  markers, and are expected to be confused on short or dialogue-heavy text.
  They share a family, so the gates are identical.
- Directive detection is a lexicon with a small guard list; verbs outside it are
  missed.
- Genre classification is English-only.
