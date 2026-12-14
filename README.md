# cognitive-stylometry-lab

Landing page and analysis tool for cognitive stylometry, with text
intake and copy-paste export.

> **What this repo actually is:** a landing page
> (`index.html` + `styles.css` + `script.js`) plus the rule engine it
> runs (`worker/src/engine.js`), served as static files by GitHub
> Pages at
> <https://1243353366.github.io/cognitive-stylometry-lab/>. Analysis
> runs **in the browser**: no server, no upload, and no IP
> addresses collected, stored, or transmitted. The only storage
> is disclosed on the page: an opt-in local baseline and a
> counts-only session cookie (see Honesty notes). The
> analysis is rule-based and template-driven — there is no language
> model. Python modules (`bridge/`, `corpus/`, `screenshot/`) do the
> same work locally, and `worker/` is an optional server deployment
> for anyone who wants token-based retrieval; the live page does
> not call it.

## Who this is for

Five ordinary use cases, not niche intelligence problems:

1. **Someone receives an alarming allegation** and needs to separate
   firsthand information from hearsay.
2. **Someone is trying to understand how a rumor changed as it
   spread** — what the first account said, and what changed in each
   retelling.
3. **Someone receives a threatening message** and needs to preserve
   its context without jumping to conclusions.
4. **Someone is supporting a person in crisis** and needs to
   distinguish what that person explicitly communicated from what an
   observer inferred. The message says "I can't do this anymore" —
   that is what was said. That the person intends to harm themselves
   is an inference, and a dangerous one to treat as known.
5. **Someone is trying to understand why two people remember the
   same event differently.** One says "I saw him take the phone";
   the other says "Someone told me he took it." Those are different
   kinds of claims — firsthand vs. hearsay — and the difference is
   visible in the wording itself, before anyone asks who is right.

## The central principle

> Help people understand what was said, what is known, what is inferred, and what remains unknown.

Every output sorts into four buckets — **said / known / inferred /
unknown** — and the layers exist to serve those buckets. Inferred
items are labelled as inferred and never upgraded to known; unknowns
stay unknown until new evidence arrives. The public-facing output
renders those buckets as a summary plus seven sections: Original statement, Action
structure, Information source, Evidence, Narrative changes,
Uncertainty, Next steps.

Before any of those sections run, **layer 0** decides what kind of text this
is — narrative, testimony, policy, procedure, instruction, argument, research,
reflection, or a mix — and switches the readings to fit. A policy document's
bullets are directives, not segments that failed to name an actor or state a
source, so the agency-omission and source-attribution readings are suppressed
there and reported as their own pattern instead. See
[docs/document-genre-layer.md](docs/document-genre-layer.md).

## What this will never do

A hard guardrail, on the same level as no diagnosis, no verdict, and
no credibility assignment: this tool must never produce a credibility
score, a lie / danger / mental-illness / trustworthiness
classification, or anything that functions as one of those under
another name. A person with fragmented writing might be telling the
truth. A polished person might be fabricating. Someone experiencing
suicidal thoughts needs human support, not a linguistic
classification. The tool should improve the quality of human
judgment, not replace it.

## Two audiences

The public-facing version is built around communication clarity and
evidence provenance, with the more technical stylometry research
underneath it:

- **Ordinary people** who need help understanding complicated
  communications. They see what is established, what is reported,
  and what is still uncertain. They do not see a 40-feature
  linguistic profile.
- **Researchers and forensic linguists** who need rigorous
  methodology. They get the layers, the corpus and database, the
  annotator's full feature set, and the Further Reading.

Making careful reasoning accessible without pretending that human
behavior can be reduced to a score — that is the practical
opportunity here.

## The idea

CogniTrace combines forensic linguistics, cognitive process mapping,
discourse analysis, and adversarial review to study how writing reflects
reasoning, narrative control, and interaction patterns — with competing
hypotheses, counterevidence, and a bias audit, so a profile is testable
rather than self-reinforcing.

A strong stylometric match is not proof of identity. It is one piece of
evidence that requires verification, calibration, and skepticism. Nothing
here diagnoses anyone, issues a verdict, or assigns credibility.

## View it

Open `index.html` in a browser, or serve the folder:

```sh
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Files

| File | What it is |
| --- | --- |
| `index.html` | Landing page: method, features, audit, interaction system, forensic and stacked-profile sections, evidence intake |
| `styles.css` | Page styling |
| `script.js` | 200-word gate, in-browser analysis through the lazily imported engine, export copy, and the stacked profile rendered from `PROFILE_LAYERS` |
| `usage.js` | Disclosed usage-count session cookie: aggregate counts only (scans, export copies, genre distribution), no IP address, no text, no identifier, no fingerprinting signals; fails open if cookies are blocked |
| `test/page.test.mjs` | Holds the no-backend arrangement together: the engine must stay browser-loadable, the page must make no network call and show no token controls, and the local pipeline must still produce the seven sections (8 tests) |
| `bridge/profile.py` | Complementary Python bridge: the same seven-layer stack, observations, and profile-formation rules (stdlib only, no analysis, no diagnosis) |
| `bridge/__init__.py` | Package marker (imports nothing, so `python3 -m bridge.profile` runs cleanly) |
| `bridge/test_profile.py` | Tests for the bridge (24 tests, stdlib unittest) |
| `docs/conflict-spectrum.md` | The full spectrum of conflict behavior — research constructs, descriptive categories, and the six-question profile |
| `docs/observing-vs-inferring.md` | Observing communication vs. inferring psychology — what writing can and cannot support, sample-size framework, and research accuracy |
| `docs/behavioral-attribution.md` | Behavioral attribution through language and digital expression — stylometry, thinking style, emotional signatures, attachments, and cross-domain authorship attribution |
| `docs/post-translation-authorship.md` | How intelligence agencies detect authorship post-translation — cognitive stylometry, translationese, LLM fingerprints, scrubbing methods, and the limits of anonymization (author's own research note; some claims may be wrong) |
| `docs/forensic-behavioral-analysis.md` | Forensic behavioral analysis layer (proposed, not implemented) — discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, and confounds |
| `docs/ai-detection-vs-ai-stylometry.md` | AI-generated text detection vs. AI linguistic fingerprint analysis — Pangram baseline, feature families, three-layer research design (the source called it two-layer; it lists three), and both research questions (model identity and model contribution) |
| `docs/emotional-forensics.md` | Emotional and Affective Linguistic Forensics (EALF) — observable emotional expression, change from baseline, distinct emotional states, and why it is not diagnosis |
| `docs/fiction-myth-medium.md` | Fiction and myth as a medium for uncomfortable topics — adjacent research, competing explanations ordinary-first, no confession/diagnosis score, genre proposal not implemented |
| `docs/stylometry-action-pronouns.md` | Action verbs + pronoun distancing layer — observed counts/shares only, no distancing score, synthetic misuse extremes as warnings, directive genre not assessed |
| `docs/grievance-stalking.md` | Grievance/resentful stalking research note — Mullen typology, rumination/memory, self-worth and revenge reward, cyberbullying adjacency, externalised self-regulation hypothesis, borrowed-strength cross-reference, sourced strategy-literature section (Mao, attrition, wedge/coalition splitting, social engineering, Sherman, Sun Tzu, Machiavelli, Greene as popular claims not findings; attacker mechanism analytically, signatures, lawful defence, letter-vs-purpose seams, combined tagging with author's incentive-dependency-leverage-framework + malicious-compliance-prevention), leverage checklist as evidence questions; recognition/separation only, no provocation, unverified claims labelled |
| `docs/document-genre-layer.md` | Layer 0 — document genre classification, the eight genres and their families, the gates that follow from the reading, mixed-document detection by block, and what the rule set cannot do |
| `docs/stacked-profile.md` | Stacking the layers into a profile — how the seven layers combine, with profile-formation rules and where they must not collapse |
| `docs/neuropsych-patterns.md` | Neuropsychological and Personality-Associated Linguistic Variation — pattern-matching across NPD, BPD, autism, and ADHD as population-associated patterns, with differential interpretation, never a diagnosis |
| `docs/reading-list.md` | Reading list across three levels (clinical, linguistic/communication, stigma and diagnostic bias) — 10 papers plus a companion paper on clinician attitudes to BPD, with an evidence-maturity table and a prohibition on assigning labels from writing alone |
| `docs/harm-communication.md` | Harm communication — allegations, threats, and suicidal communication as three separate pathways (verbs: agency, action, intentionality, temporality, modality, negation, causality, responsibility), with a support-first response and no universal risk score |
| `docs/positive-negative-relational-space.md` | Positive/negative/relational space framework — baseline caution, directive ≠ event, disclosed opposite-instructions (scraper vs human) experiment, channel recorded with claim, no score |
| `docs/untested-sweep-2026-12-12.md` | UNTESTED sweep: real-browser axe/Ladybird, canary contrast fix, per-layer FP/FN synthetic |
| `docs/scope-and-test-quality.md` | Scope discipline — discover broadly, implement narrowly, verify completely; core/research-backlog/future/out-of-scope buckets; test count is not coverage (failure modes, regression, independent expected results, negative, integration, false positives/negatives) |
| `docs/evidence-and-silence.md` | Evidence and silence — distinguishing personal experience from assumptions, hearsay, and inference; what silence does and does not establish; and why odd specificity is not proof (rumors gain vivid false details as they are retold) |
| `docs/allegation-specificity.md` | Allegation structure and evidentiary specificity analysis — eight dimensions (granularity, contextual embedding, interaction detail, unusual details, source provenance, temporal stability, external verifiability, claim expansion), specificity vs. verifiability, CBCA / Reality Monitoring / narrative change, allegation genealogy and certainty inflation |
| `docs/forensic-linguistic-provenance.md` | Forensic linguistic analysis of allegation provenance and narrative construction — three layers (stylometric baseline, narrative/source monitoring, action-verb/agency analysis), verb categories and feature matrix, stylometric control, experimental design, narrative agency drift |
| `docs/corpus-and-database.md` | Research corpus and relational database — two connected systems (UTF-8 corpus + PostgreSQL provenance), four collections, annotation layers, pilot of ~120 samples, QA, build order |
| `docs/screenshot-ingestion-and-explainer.md` | Screenshot ingestion and the plain-language explainer — caller-supplied records, best-evidence tiers 0–3, no OCR, no authenticity claim, summary plus seven public sections over the four buckets (said / known / inferred / unknown), guardrail and two audiences |
| `corpus/` | Working implementation: PostgreSQL schema, Python ingestion pipeline (stdlib only), codebook, data dictionary, JSON schemas, synthetic sample data, 41 tests |
| `corpus/scripts/document_genre.py` | Layer 0: document genre classification and the gates that follow from it (stdlib only, surface form only, uncalibrated) |
| `screenshot/` | Screenshot ingestion (`ingest.py`: record, SHA-256, tiers, genre read, annotations of the supplied transcription) and the plain-language explainer (`explain.py`: rule-based, layer-0 gated, seven sections, limits and guardrail stated, plus summary and two-record comparison, 200-word minimum) — 80 tests |
| `worker/test/genre.test.mjs` | Layer-0 behaviour in the JavaScript engine: directive detection, gates, mixed documents, fail-open gates (11 tests) |
| `CHANGELOG.md` | Dated changes, including the review findings fixed in the same pass |
| `LICENSE` | MIT |

## The profiling tool this is working toward

A tool that profiles how someone thinks and acts from what they wrote —
not a diagnosis. Observations first, tendencies only with frequency and
context, and no personality or mental-health diagnosis from writing alone.

## Forensic behavioral analysis

See [docs/forensic-behavioral-analysis.md](docs/forensic-behavioral-analysis.md) — a proposed layer, not implemented: discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, and confounds, with authorship, profiling, identity, provenance, and behavioral interpretation kept as separate propositions.

## AI detection vs. AI stylometry

See [docs/ai-detection-vs-ai-stylometry.md](docs/ai-detection-vs-ai-stylometry.md) — separate detection (Pangram baseline) from linguistic fingerprint analysis, with a three-layer design (the source called it two-layer; it lists three: human authorship, machine contribution, joint provenance) and both research questions: which model produced a passage, and what AI contributed regardless of model.

## Emotional forensics and the stacked profile

See [docs/emotional-forensics.md](docs/emotional-forensics.md) (EALF — a separate layer: observable emotional expression and change from baseline, not diagnosis) and [docs/stacked-profile.md](docs/stacked-profile.md) (how all seven layers stack into a profile, with profile-formation rules: convergence across independent layers, baseline / threat / recovery, competing hypotheses, and no diagnosis or verdict). For pattern-matching across NPD, BPD, autism, and ADHD, see [docs/neuropsych-patterns.md](docs/neuropsych-patterns.md) — population-associated patterns with differential interpretation, co-occurrence and dimensional traits acknowledged, and the system allowed to return "consistent with several explanations", "insufficient evidence", "context-dependent", or "conflicting indicators" instead of forcing a label. The literature behind it is in [docs/reading-list.md](docs/reading-list.md) — 10 papers plus Baker & Beazley (2022) on clinician attitudes to BPD, organized by linguistic structure, emotional expression, social-pragmatic communication, and observer bias, with identifying any diagnosis from writing alone rated "insufficient" and assigning labels from writing alone explicitly prohibited.

## Harm communication

See [docs/harm-communication.md](docs/harm-communication.md) — allegations, threats, and suicidal communication as three separate pathways with different standards of evidence, built around verbs (agency, action, intentionality, temporality, modality, negation, causality, responsibility). Primary use is a tool for someone reading a concerning message, with human review and a support-first response — not a bulk system that analyzes large collections of text to identify people. No universal risk score, no automated credibility judgments, no negative risk prediction from the absence of warning language, and no covert monitoring of private communications. When distress is detected it helps someone respond directly and compassionately, and points to 988 (US) or 911 in immediate danger. It also distinguishes outward moral outrage from inward guilt and moral injury, and adds translation-induced emotional distortion (§8): compare original and translated accounts for changes in certainty, urgency, emotional intensity, and agency — especially in multilingual investigations.

## Evidence and silence

See [docs/evidence-and-silence.md](docs/evidence-and-silence.md) — a source-of-knowledge layer: personal experience vs. witnessed vs. hearsay vs. assumption vs. inference, with what to record for every claim. On silence: usually very little can responsibly be concluded without context — silence is not an admission, not a denial, not consent, and not withdrawal of consent, and not evidence of emotional state. And the flipped script on specificity: rumors gain specific, vivid, false details as they are retold, so the test is not how detailed an allegation is but how much of the detail is checkable, how much was present in the earliest version, and where each detail came from.

## Allegation structure and evidentiary specificity

See [docs/allegation-specificity.md](docs/allegation-specificity.md) — the flip from profiling the person making an allegation to examining the structure and evidentiary quality of the allegation itself. Eight dimensions, the specificity-vs.-verifiability distinction (checkable vs. only asserted vs. changing vs. introduced by someone other than the original source), CBCA (Oberlader et al. 2016, corrected figures: 55 studies, g = 0.98, I² = 91.71% — not a lie detector), Reality Monitoring, and Peace et al.'s narrative-change study (147 sets of allegation statements), plus allegation genealogy and certainty inflation: "I heard that something happened" becoming "I know exactly what happened" with no new evidence entering the chain. Central question: how do specificity, source provenance, corroboration, and narrative transformation interact in determining the evidentiary quality of allegations?

The three-layer synthesis is in [docs/forensic-linguistic-provenance.md](docs/forensic-linguistic-provenance.md). In plain words: the author is curious about how people think. Lexical choices, grammatical structures, and action verbs provide observable evidence about how a person constructs and communicates an account. Their relationship to stable individual characteristics and emotional states must be established empirically. So the project reads how an account is told, where the information supposedly came from, and how actions and responsibility are described, not whether the account is true. Stylometry itself is an established field, not a new invention here; what's combined is stylometry with source monitoring and action-verb/agency analysis, with a verb-category table, a verbs-to-reality-monitoring feature matrix, the stylometric control (within-person, comparable conditions — a shift toward certainty and direct agency is not automatically deception), a four-factor experimental design (source × transformation × time × language), and narrative agency drift — tracking who becomes the grammatical actor, whether an uncertain action becomes intentional, whether an inference becomes a claimed observation. Overarching question: can the three layers jointly characterize how allegations are constructed and transformed, while distinguishing linguistic change from changes in underlying evidence?

## Corpus and database

See [docs/corpus-and-database.md](docs/corpus-and-database.md) and the working implementation in [`corpus/`](corpus/README.md): a research corpus (UTF-8 text files, never overwritten) plus a PostgreSQL database recording provenance, annotations, and analysis (10 tables). Four collections — baseline, first-account, retelling, transformation — with a pilot target of ~120 samples, separate annotation layers (source attribution kept separate from evidential status), and a build order that puts the codebook and schema before any statistical modelling. Run it with `python3 -m unittest discover -s corpus -v`, then `python3 -m corpus.scripts.ingest --manifest corpus/data/manifest.json --corpus-dir corpus`.

## Screenshot ingestion and the plain-language explainer

See [docs/screenshot-ingestion-and-explainer.md](docs/screenshot-ingestion-and-explainer.md). The caller supplies a screenshot record (a JSON object with a transcription of what the screenshot shows); the module records what was supplied and what was missing, computes a SHA-256 of the image file when one is given, assigns a best-evidence tier 0–3 (mirroring Causation's intake module), and runs the supplied transcription through the corpus annotator. There is **no OCR** — the transcription is as supplied by the caller, and **no authenticity claim** is made. **Minimum sample: 200 words** — this method is meant for more than a couple of sentences, so a shorter transcription does not run and fails with "we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger." The landing page enforces the same minimum on typed text and text files, counted locally in the browser. The explainer then sums the whole record up in plain words — what was said, what is known, what is inferred, what remains unknown — and renders the result for a non-technical reader in seven sections — Original statement, Action structure, Information source, Evidence, Narrative changes, Uncertainty, Next steps — with the limits and the guardrail stated. It is rule-based and template-driven, not a language model, and it cannot add new knowledge. A second record can be compared to show narrative changes between accounts.

```sh
python3 -m screenshot.ingest --input record.json --out ingested.json
python3 -m screenshot.explain --input ingested.json
python3 -m screenshot.explain --input first.json --compare second.json
python3 -m unittest discover -s screenshot -v   # 58 tests
```

## The Python bridge (complementary, second language)

The stacked profile is implemented twice, on purpose: once in JavaScript (`script.js`, `PROFILE_LAYERS`, rendered into the `#profile` section of the landing page) and once in Python (`bridge/profile.py`). Same seven layers, verbatim, in both; the Python side enforces the rules, the JavaScript side renders the list. Same guard in both — a single layer never establishes a dimension, conflicting layers force uncertainty, and the profile has no diagnosis and no verdict.

```sh
python3 -m bridge.profile demo    # illustrative stacked profile (JSON)
python3 -m bridge.profile layers  # the seven layers
python3 -m bridge.profile --help  # all options (demo is the default)
python3 -m unittest discover -s bridge -v   # 24 tests
```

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
- Word counting and analysis both happen in the browser. The sample
  is never uploaded, so there is nothing to store, retain, or delete.
  The page says so before you submit, and the export is the only copy
  of a result.
- **No IP addresses, by design.** The tool does not collect, store,
  or transmit IP addresses: there is no server and the page makes no
  network calls, so there is nothing to leak. Honestly: the host
  serving the page necessarily sees a visitor address to serve it,
  and on reload the counts cookie is sent back to this site's host
  and may be logged by the host alongside that address; the tool
  itself collects and aggregates nothing remotely.
- **Usage cookie, disclosed.** One first-party session cookie
  (`usage.js`) holds aggregate usage counts only — scans run,
  exports copied, a count per document genre. No text, no
  identifier (not even the canary session tag), no fingerprinting
  signals. Session-scoped on purpose: it resets when the browser
  session ends (browsers with session restore may restore the
  session cookie), is path-scoped to this page, `SameSite=Strict`
  (the cookie is only read client-side, so nothing needs it sent on
  cross-site navigation), `Secure` on HTTPS, and clears in the same
  one click as the opt-in local profile. Blocked cookies fail open;
  the tool works identically. With no server, counts are visible to
  the user in the export and are never aggregated remotely —
  monitoring without a collector.

## Validation

- Calibration pass 2 on synthetic samples (2026-12-10): 60 labelled
  segments + 3 whole samples, ground truth by construction, no user
  submissions ever used. Source accuracy 0.650 with zero false
  claims (all 21 misses fall to "unknown"; majority-class baseline
  0.400, claimed-class-only accuracy 0.417), agency recall 0.776,
  modality recall 0.789, blind raters unanimous on the 19-segment
  pass-2 subset. Pass 1 scored 0.822 on an easier 45-segment set
  whose disputed labels pass 2 corrected; the lower number is the
  honest one. Genre calibration (64 short synthetic samples):
  genre accuracy 0.469, family 0.641, blind AI raters 23–24/24 on
  a subset — see [docs/genre-calibration.md](docs/genre-calibration.md).
  Synthetic numbers, not real-world performance. See
  [docs/calibration-pass-2.md](docs/calibration-pass-2.md); dataset
  and runner in `calibration/`.

Free, open-source checks gate commits via pre-commit
(`.pre-commit-config.yaml`): Ruff for Python, SQLFluff (PostgreSQL
dialect) for the schema, markdownlint for the docs, JSON/YAML syntax,
private-key detection, ESLint and `node --check` for `script.js`,
and the 152
Python unit tests (bridge, screenshot, corpus, calibration), the Worker
tests (`node --test worker/test/*.mjs`, 25 tests including
Python/JavaScript parity), and the page tests (`node --test
test/*.mjs`, 8 tests). Enable with
`pip install pre-commit && pre-commit install` (needs `node`,
`python3`, and `sh` on PATH for the local hooks); run everything
with `pre-commit run --all-files`.

The corpus schema was executed against PostgreSQL 16.2 on
2026-12-08: all 10 tables created, and a second run succeeded
(`IF NOT EXISTS` throughout, so re-running is safe, though it will
not apply changed table definitions). The test suite still checks it statically only,
because no PostgreSQL server is assumed.

HTML and CSS are not gated locally (no Node project in this repo);
they were checked with html-validate, stylelint, and axe on
2026-12-08. Live-page checks (the W3C HTML and CSS validators, PageSpeed
Insights) can run against the public Pages URL; they cannot run
pre-commit. WAVE is deliberately not adopted (API key + network
dependency; see docs/scope-and-test-quality.md redundancy rule) —
axe + Pa11y htmlcs are the accessibility receipts, manual WAVE
extension an on-demand human check only.

## Known limitations

- No backend, by design: analysis is a pure function of the text and
  runs in the browser, so there is no server to keep up, no sample
  stored anywhere, and no retention window. `worker/` is an optional
  server deployment kept for anyone who wants stored submissions with
  token retrieval; it is **not currently deployed**, and the live page
  does not call it. See [worker/README.md](worker/README.md).
- A result cannot be retrieved later, because no result is stored.
  Copy the export before leaving the page. The disclosed session
  cookie holds usage counts only, never results or text.
- No CI; validation is the local pre-commit gate above, plus
  live-page checks against the Pages URL.
- No PDF parsing or OCR upload endpoint; text intake only.
- There is no booking system; the header button is labelled
  "Analyze a sample" and scrolls to the intake section.
- The landing-page doc links point at the GitHub repo view, not at
  relative `.md` files, because a Pages deployment would convert
  `.md` to `.html`.

---

Thanks for reading. More of my work: [github.com/1243353366](https://github.com/1243353366).

---

Part of a connected body of work on evidence, amplification, and extraction:
[Cage the Amplification](https://github.com/1243353366/cage-the-amplification) ·
[Causation](https://github.com/1243353366/causation) ·
[cognitive-stylometry-lab](https://github.com/1243353366/cognitive-stylometry-lab) ·
[Lacuna](https://github.com/1243353366/lacuna-forensics) ·
[one-pixel-tollbooth](https://github.com/1243353366/one-pixel-tollbooth) ·
[aadi-forge](https://github.com/1243353366/aadi-forge)
