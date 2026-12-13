# Scope discipline and test quality

The framework sections below are a shared template used across the author's
repositories, deliberately identical so the rule does not drift; the bucket
table and current-state assessment at the end are specific to this repository.

> **Discover broadly. Implement narrowly. Verify completely.**

Scope creep is not curiosity. The failure pattern is: identify a problem,
find an interesting mechanism, discover that mechanism connects to another
problem, expand the architecture to account for the connection, and let the
original project become substantially larger. The correction is to separate
discovery from implementation. A useful discovery is not automatically a new
requirement, and expansive thinking does not require every thought to become
an architectural commitment.

## Four buckets, decided explicitly

Every idea, mechanism, component, and connection belongs in exactly one
bucket for the current version. Moving an item between buckets is a decision,
recorded as such — not something that happens because code was easy to add.
Verification owed on core scope is part of core scope, not research backlog:
parking it there would let core claim completeness it has not earned.

| Bucket | Question it answers |
|---|---|
| **Core scope** | What must work — and be verified — for this version to be complete? |
| **Research backlog** | What interesting things have been discovered but not yet earned implementation? |
| **Future scope** | What named items genuinely belong in the next version, after core is verified? |
| **Out of scope** | What is deliberately not being built, even if possible or interesting? |

1. A discovery enters the research backlog by default. Promotion needs a
   stated reason tied to the project's purpose, not mere adjacency.
2. Core scope is frozen while it is being verified. New connections found
   during verification go to the backlog; they do not reopen core.
3. Out of scope is a positive decision, named so it is not re-litigated or
   quietly re-added. A deferred governance decision is future scope, not out.
4. If everything is core, nothing is. A core that cannot be listed on one
   screen is not yet scoped. Future scope must name items, not tautologies.

## Test-suite quality: count is not coverage

A large test suite is useful, but — hypothetical example — 400 tests do not
necessarily mean 400 independent behaviors have been validated. Count
measures how many checks exist, not how many distinct behaviors, failure
modes, or error directions they can catch. The criteria below are normative
(must/should), not a description of this repository's current suite; the
current-state assessment after the bucket table says where this repo stands.

| Quality | Criterion |
|---|---|
| **Failure-mode coverage** | Tests must target important failure modes — malformed input, missing dependencies, unavailable services, interruption, concurrency, boundaries — not only the happy path. |
| **Regression detection** | Tests must be able to fail when correct behavior breaks; golden baselines/pinned outputs should exist where drift matters, and each fixed defect should gain a regression test. |
| **Independent expected results** | Expected values must come from a source independent of the implementation — hand-computed cases, a second implementation, published data, held-out sets — never the code's own output copied back. A classifier must not validate itself with its own predictions. |
| **Negative tests** | Inputs that must be rejected, refused, or labelled insufficient must be tested as explicitly as inputs that must succeed. |
| **Integration tests** | Components must be tested across real boundaries, not only in isolation; relational failures live between components. |
| **False positives and false negatives** | Where the system detects or classifies, both error directions must be measured and reported separately; neither alone is the quality claim. Where it does not classify, the equivalent both-directions check (e.g. friction applied vs withheld, refusal vs compliance) must be named instead. |

Mutation testing, property tests, and independent adversarial review are
adopted only where they earn their surface. An unavailable validator is
UNTESTED, not passed.

## Redundancy: fail loudly or boost, never fail silently

A redundant check earns its place only if it does one of two things:

1. **Fails loudly.** It runs, returns a clear pass/fail signal (exit
   code), and stops the pipeline on failure so a human can fix it or
   bypass it manually. Missing tool, missing network, timeout, or
   crash is a loud failure with a named cause — never a silent pass,
   never reported as green, never retried-and-hidden. No
   wait-and-retry logic around validators: retrying a failed check
   until it passes is hiding a silent failure. If it fails, it fails.
2. **Boosts the system.** It adds genuinely independent coverage — a
   different engine, rule set, or artifact space — not a second
   wrapper around the same engine producing duplicate confirmation.

Redundancy that does neither is a dependency that can fail silently
and break everything else. It is not adopted, however nice it sounds.

Applied to accessibility validation here:

| Layer | Role | Failure behavior |
|---|---|---|
| axe-core (Chromium + Ladybird) | Primary receipt (dated one-off runs 2026-12-12, not wired into CI/pre-commit; no axe script in repo) | Violations found were fixed and re-verified; incomplete (e.g. gradient contrast, 230 nodes lab) is reported as incomplete, never as pass. Calling it a gate would overclaim automation that does not exist |
| Pa11y `--runner htmlcs --threshold 0 --level error` | Secondary manual check, different engine (HTML CodeSniffer, not axe; Pa11y is a multi-runner wrapper, pinned to the single htmlcs runner so attribution stays with one engine) | Optional dev script `scripts/pa11y-gate.sh`, not wired into CI/pre-commit; stops at first failing target; warnings/notices included in output so contrast abstentions (231 lab) are visible, only errors fail; exit 1 = errors, 2 = npx missing, 3 = tool failure/remote target rejected; 60s timeout; no retries. npx downloads pa11y@10.0.0 (transitive deps unpinned, caches in ~/.npm and ~/.cache/puppeteer) — that surface is why it stays optional. Its config passes `--no-sandbox` unconditionally, so the script rejects remote URLs: local/trusted files only |
| Manual browser-extension check (e.g. WAVE extension) | Human sanity check, on demand | Manual by design; not automated, not a pipeline dependency, and provides zero current coverage until a human actually runs it and records the result — it is a fallback, not a layer with a receipt |
| WAVE API | **Not adopted** | Requires registered key + credits and a network call; an API outage or rate limit could fail silently behind a green pipeline. WAVE remains UNTESTED, deliberately not chased; no borrowed or scraped keys, ever |
| Ensemble wrappers (many engines behind one tool) | **Not adopted** | One broken dependency can be swallowed by the wrapper; failure attribution disappears |
| "oxaria" (claimed Rust/litehtml contrast binary) | **Unverified claim, not adopted** | Claim supplied in conversation 2026-12-12 (no source given); searched that day (web, crates.io, GitHub): no Rust accessibility tool by that name found. Rust bindings for litehtml do exist (`litehtml`/`litehtml-sys` crates), but litehtml itself is a C++ HTML/CSS layout engine that does not draw and is not fully standards-compatible, so "calculates CSS contrast perfectly" is unsupported. A tool that cannot be verified to exist cannot fail loudly or boost anything; it stays in the research backlog until a real artifact, source, and license are produced |

This section and `scripts/pa11y-gate.sh` are duplicated in the
sibling repository (aadi-forge / cognitive-stylometry-lab) with only
default targets differing; keep copies in sync or record divergence —
duplicated redundancy that drifts silently is the failure mode above.

The rule generalizes beyond accessibility: any validator, checker, or
redundant layer added to these repositories must name, before
adoption, (a) what independent coverage it adds, and (b) exactly how
it fails — loudly, with what signal, and what a human does next.
Unavailable validator = UNTESTED, not passed (above) is the same
philosophy at the reporting layer.

## This repository's buckets

| Bucket | Contents |
|---|---|
| Core scope | Browser-only seven-section explainer (said/known/inferred/unknown), Layer 0 genre gates, screenshot ingestion, calibration with honest numbers, disclosed canary + local-only usage cookie, action-verb/pronoun observed counts with no score, corpus/PostgreSQL provenance design + pipeline, bridge/profile, stacked-profile layers, research-doc corpus. The `worker/` server code is core-scope code kept optional and not deployed; browser-only is the deployed core, and deploying the worker is out of scope below. Fiction/myth research doc is core corpus; a fiction/myth genre category is future scope, not the same item. Core verification owed: corpus pilot completion. WAVE deliberately not adopted (see redundancy section), so it is not verification owed; axe (dated receipt) + Pa11y htmlcs (optional manual script) are the receipts; Pa11y gives no contrast corroboration (both engines abstained on ~230 gradient/alpha nodes; only the canary badge ratio is computed). Real-browser axe-with-contrast and per-layer FP/FN done 2026-12-12 (docs/untested-sweep-2026-12-12.md). |
| Research backlog | Verifying whether any real "oxaria"-like Rust contrast tool exists (claim unverified 2026-12-12; no adoption without artifact/source/license); genre classifier improvement (weakest layer; argument/research 0/8); proposed forensic-behavioral layer (not implemented). |
| Future scope | Fiction/myth genre category, only after held-out calibration shows it earns its surface. |
| Out of scope | Diagnosis, lying/dangerousness/trustworthiness verdicts, any credibility/distancing score, deploying a server or owner-aggregate collector, calibrating on real user submissions, WAVE API or any borrowed/scraped API key, silent-retry validator logic, ensemble accessibility wrappers, and unverified tools (e.g. "oxaria") as dependencies. |

Current state vs criteria: calibration pass 2 and genre calibration report both error directions partially (confusion matrix, zero false claims on the pass-2 set; hard negatives produce false claims, see sweep doc); Python/JS parity is the independent-implementation check; negative tests cover under-200 gate and directive not-assessed; real-browser axe TESTED (contrast defect found+fixed+re-verified, WAVE UNTESTED and deliberately not adopted, see redundancy section); per-layer FP/FN measured synthetic; mutation UNTESTED.
