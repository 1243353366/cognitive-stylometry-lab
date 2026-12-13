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

## This repository's buckets

| Bucket | Contents |
|---|---|
| Core scope | Browser-only seven-section explainer (said/known/inferred/unknown), Layer 0 genre gates, screenshot ingestion, calibration with honest numbers, disclosed canary + local-only usage cookie, action-verb/pronoun observed counts with no score, corpus/PostgreSQL provenance design + pipeline, bridge/profile, stacked-profile layers, research-doc corpus. The `worker/` server code is core-scope code kept optional and not deployed; browser-only is the deployed core, and deploying the worker is out of scope below. Fiction/myth research doc is core corpus; a fiction/myth genre category is future scope, not the same item. Core verification owed: WAVE (API key required, owner registration); corpus pilot completion. Real-browser axe-with-contrast and per-layer FP/FN done 2026-12-12 (docs/untested-sweep-2026-12-12.md). |
| Research backlog | Genre classifier improvement (weakest layer; argument/research 0/8); proposed forensic-behavioral layer (not implemented). |
| Future scope | Fiction/myth genre category, only after held-out calibration shows it earns its surface. |
| Out of scope | Diagnosis, lying/dangerousness/trustworthiness verdicts, any credibility/distancing score, deploying a server or owner-aggregate collector, calibrating on real user submissions. |

Current state vs criteria: calibration pass 2 and genre calibration report both error directions partially (confusion matrix, zero false claims on the pass-2 set; hard negatives produce false claims, see sweep doc); Python/JS parity is the independent-implementation check; negative tests cover under-200 gate and directive not-assessed; real-browser axe TESTED (contrast defect found+fixed+re-verified, WAVE still UNTESTED key-gated); per-layer FP/FN measured synthetic; mutation UNTESTED.
