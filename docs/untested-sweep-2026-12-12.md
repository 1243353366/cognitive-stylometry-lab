# UNTESTED sweep — 2026-12-12

Real-browser axe, Ladybird rendering, and per-layer FP/FN beyond
existing calibration. Synthetic labelled additions; labeller read the
implementation first (not blind, single labeller) — rates will not
transfer to real text. Guardrails unchanged: no credibility,
diagnosis, lying, or dangerousness classification.

## Accessibility — axe real Chromium / Ladybird

axe-core 4.14.1 in Chrome Headless Shell 160 (Playwright, /tmp) and
inside Ladybird 2026.50.1 alpha (WebDriver): identical results.

- **FAIL found and fixed**: `.canary-badge` paragraphs rendered
  `#a8bfd9` on `#fff8db` = 1.77:1 (`color-contrast` serious, 11
  nodes). `.upload-copy p{color:var(--muted)}` beat the badge colour
  inherited from the container. Fix: `.canary-badge p{color:inherit}`.
  **Re-verified post-fix**: axe in Ladybird 2026.50.1 — lab
  violations [], 43 passes, 230 contrast incomplete (gradients).
  Contrast ratios computed: light `#3d2e00`/`#fff8db` 12.40:1,
  dark `#ffe9a8`/`#3a2f05` 11.00:1 (before fix 1.77:1).
- 230 contrast nodes incomplete (gradient backgrounds
  undeterminable) — incomplete is not a pass. Flat-background palette
  ratios computed fine. 43 passes. jsdom cannot clear contrast.
- **WAVE still UNTESTED**: API key + credits required, owner must
  register. No key invented.

## Per-layer FP/FN

- **Genre** existing 64: acc .469, family .641; narrative is the FP
  sink (P=.211), argument/research 0/8. Length fixes nothing
  (repeating to ≥200w still .469) — feature set binds. Synthetic 24:
  acc .625. Directive gate suppression TP23 FP11 FN1 TN29 (P=.676
  R=.958): exposition→directive also suppresses, true FP 11/40;
  gate ignores confidence (12 suppressions at low confidence).
  Fail-open intent is inverted — over-suppression. Not fixed here;
  gating on confidence is the named next change.
- **Source attribution** existing acc .650; synthetic hard acc .400,
  claimed TP11 FP1 FN34. "Zero false claims" fails hard negatives:
  quoted firsthand and hypothetical firsthand both claimed.
  **Fixed**: quoted firsthand → hearsay, hypothetical → unknown
  (Python + JS parity). Coverage remains the story (3 patterns,
  R~.25 on hard set). Dataset label inconsistency noted
  (probably/maybe/might/obviously labelled both ways).
- **Agency** existing micro P=.923 R=.632; synthetic P=.860 R=.537.
  Actor = segment-initial pronoun only; named actors all FN.
- **Modality** existing P=1.0 R=.682; synthetic P=.643 R=.529.
  **Defect fixed**: substring matching fired on life/mighty/
  unplanned — word boundaries now (Python + JS).
- **Pronoun counts** strongest layer: micro P=.986 R=.958.
  Fixed: it'll/he'll/she'll/one's added.
- **Verb semantics** micro P=.886 R=.508; communication R=.100.
  Past-tense-only tiny lists. **Defect fixed**: bare "heard" was
  perception AND epistemic (double count); now perception unless
  "heard that". Abstraction understates action >half; ratios
  artefactual until lists grow.
- **Directive verb** imperative P=.615 R=.400; deontic forms all
  missed. Heading P=.600 R=.750.
- **Both-sides/profile**: fragmentation (≤5 words) and repetition
  (any repeated ≥4-letter word) definitions guarantee FP;
  named-actor account reads as agency-blur artefact.

Tests after fixes: corpus 43, screenshot 93, bridge 24,
calibration 4, Node 46/46 (parity golden unchanged).

Reproducible: `evaluation/fpfn_evaluate.py` + `evaluation/fpfn_datasets.py` + `evaluation/fpfn-report.md` + `evaluation/fpfn-results.json` (rerun post-fix; numbers above are pre-fix measurement, fixes regression-tested separately).

## Pa11y htmlcs one-off (2026-12-12, second engine)

Pa11y 10.0.0, `--runner htmlcs --standard WCAG2AA`, installed in
`/tmp` only — **no permanent dependency added**. `index.html`:
**0 errors** (errors-only run `[]`, exit 0); with warnings/notices:
238 warnings / 68 notices, of which 231 are contrast
"cannot determine" (Alpha/BgImage/Abs — transparency/gradient
backgrounds htmlcs cannot resolve; axe likewise left 230 contrast
nodes incomplete — both engines abstain on essentially the same
nodes, so Pa11y gives NO contrast corroboration; only the canary
badge ratios were computed, 12.40:1 light / 11.00:1 dark).
Remaining warnings: H42×3 (meter bars, not headings — false
positive) and H48×4 (CTA link groups; list markup arguable,
warning only, not a WCAG failure). Notices are
manual-check prompts. WAVE still UNTESTED (API key), deliberately
not chased; redundancy did not earn a permanent dependency.
