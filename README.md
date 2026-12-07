# cognitive-stylometry-lab

Landing page and demo for cognitive stylometry analysis, with PDF and
screenshot uploads.

> **What this repo actually is:** a static landing page
> (`index.html` + `styles.css` + `script.js`). It is a demo front end only.
> No file is uploaded, read, or analysed in the browser — selecting files
> only lists their names and sizes locally, and "Run demo" runs a timed
> demo state that says so throughout. There is no backend, no Stylo / LLM
> analysis code, and no test suite yet. GitHub Pages is not currently
> enabled for this repo — the Pages URL returned 404 on 2026-12-07 —
> so view it locally (below) or in the repo itself.

## The idea

CogniTrace combines forensic linguistics, cognitive process mapping,
discourse analysis, and adversarial review to study how writing reflects
reasoning, narrative control, and interaction patterns — with competing
hypotheses, counterevidence, and a bias audit, so a profile is testable
rather than self-reinforcing.

A strong stylometric match is not proof of identity. It is one piece of
evidence that requires verification, calibration, and skepticism.

## View it

Open `index.html` in a browser, or serve the folder:

```sh
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Files

| File | What it is |
| --- | --- |
| `index.html` | Landing page: method, features, audit, interaction system, upload demo |
| `styles.css` | Page styling |
| `script.js` | Upload queue listing and demo analyze state (no analysis) |
| `docs/conflict-spectrum.md` | The full spectrum of conflict behavior — research constructs, descriptive categories, and the six-question profile |
| `docs/observing-vs-inferring.md` | Observing communication vs. inferring psychology — what writing can and cannot support, sample-size framework, and research accuracy |
| `docs/behavioral-attribution.md` | Behavioral attribution through language and digital expression — stylometry, thinking style, emotional signatures, attachments, and cross-domain authorship attribution |
| `docs/post-translation-authorship.md` | How intelligence agencies detect authorship post-translation — cognitive stylometry, translationese, LLM fingerprints, scrubbing methods, and the limits of anonymization (author's own research note; some claims may be wrong) |
| `docs/forensic-behavioral-analysis.md` | Forensic behavioral analysis layer (proposed, not implemented) — discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, and confounds |
| `docs/ai-detection-vs-ai-stylometry.md` | AI-generated text detection vs. AI linguistic fingerprint analysis — Pangram baseline, feature families, three-layer research design (the source called it two-layer; it lists three), and both research questions (model identity and model contribution) |
| `LICENSE` | MIT |

## The profiling tool this is working toward

A tool that profiles how someone thinks and acts from what they wrote —
not a diagnosis. Observations first, tendencies only with frequency and
context, and no personality or mental-health diagnosis from writing alone.

## Forensic behavioral analysis

See [docs/forensic-behavioral-analysis.md](docs/forensic-behavioral-analysis.md) — a proposed layer, not implemented: discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, and confounds, with authorship, profiling, identity, provenance, and behavioral interpretation kept as separate propositions.

## AI detection vs. AI stylometry

See [docs/ai-detection-vs-ai-stylometry.md](docs/ai-detection-vs-ai-stylometry.md) — separate detection (Pangram baseline) from linguistic fingerprint analysis, with a three-layer design (the source called it two-layer; it lists three: human authorship, machine contribution, joint provenance) and both research questions: which model produced a passage, and what AI contributed regardless of model.

## Conflict behavior

See [docs/conflict-spectrum.md](docs/conflict-spectrum.md),
[docs/observing-vs-inferring.md](docs/observing-vs-inferring.md),
[docs/behavioral-attribution.md](docs/behavioral-attribution.md), and
[docs/post-translation-authorship.md](docs/post-translation-authorship.md).

It separates established research constructs (Thomas–Kilmann / Dual
Concern Model, Gottman's Four Horsemen, attachment, hostile attribution
bias, emotional regulation) from useful descriptive categories, and
profiles conflict by six independent questions — initiation, engagement,
motivation, emotional regulation, responsibility, and termination —
instead of assigning a fixed personality label. In particular it
distinguishes conflict *engagement* (addressing something wrong),
conflict *seeking* (challenging / testing / provoking), and conflict
*escalation* (raising pressure, stakes, or intensity), which can look
similar outwardly while having different mechanisms.

## Honesty notes

- The hero-panel percentages (82% interpretive confidence, etc.) are
  **illustrative demo values for layout only**. No analysis has run to
  produce them; the page now says so on the panel itself.
- The upload demo lists file names and sizes locally. Nothing leaves
  the browser.

## Known limitations

- No automated tests, linting, or CI.
- No real stylometry, PDF parsing, or upload endpoint.
- There is no booking system; the header button is labelled "Try the
  demo" and scrolls to the upload / intake section.
- The landing-page doc links point at the GitHub repo view, not at
  relative `.md` files, because GitHub Pages is not enabled and a
  Pages deployment would convert `.md` to `.html`.

---

Thanks for reading. More of my work: [github.com/1243353366](https://github.com/1243353366).
