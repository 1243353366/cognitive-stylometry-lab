# Calibration pass 1 — synthetic samples

First real calibration pass against the Validation section's promises
(inter-rater agreement, false positives/negatives, calibration,
provenance, counterevidence). This is **calibration pass 1 on
synthetic samples**, not validation of real-world performance.

## Boundary

Synthetic samples only, ground truth known by construction. **No
real user submissions are used in calibration, ever.** (At pass 1,
submissions were token-owned with 30-day retention; the backend was
retired 2026-12-10 and the live tool now stores nothing. Either way,
user text is not a data source.) Any future real-text calibration needs a
consented corpus protocol, separately approved.

## What was measured

- Dataset: `calibration/dataset.json` — 45 labelled segments varying
  one thing at a time (firsthand vs hearsay vs inference source
  language, active/passive/agentless agency, certainty inflation,
  rumor-retelling variants of one event, two accounts of one event)
  plus 3 whole samples (crisis, non-crisis, deliberately short
  crisis). Each segment carries constructed labels and a note on
  what was varied.
- Engine: Python annotator (`corpus/scripts/annotate.py`) and
  explainer (`screenshot/explain.py`). JS engine parity with Python
  is covered by the worker parity tests, so Python results stand
  for both.
- Runner: `calibration/run_calibration.py`, deterministic, stdlib
  only. Tests in `calibration/test_calibration.py`, including that
  a deliberately wrong label is caught.
- Inter-rater agreement: three independent reviewer agents labelled
  a 23-segment subset blind (no dataset, no constructed labels, no
  engine output), source dimension only. Raw labels in
  `calibration/raters.json`. One rater saw a typo in seg-35
  ("she she"); disclosed in that file.

## Numbers

Engine vs constructed labels, 45 segments:

- Source attribution accuracy **0.822** (37/45).
  - Firsthand: 4/7. Hearsay: 6/10. Inference: 3/4. Unknown: 24/24.
  - Every miss is a false negative into "unknown" (8 total);
    **false positives: 0**. The engine never upgrades a claim it
    cannot see; it under-claims instead.
- Agency recall **0.821** (32/39 expected labels found).
- Modality recall **0.786** (11/14 expected labels found).
- Baseline context: 24/45 segments are labelled unknown, so always
  answering "unknown" scores 0.533. On the 21 segments with a
  claimed source (firsthand/hearsay/inference), accuracy is
  13/21 = **0.619**. Several unknown labels are modality/agency
  segments whose source defaulted to unknown and which blind
  raters read as inference (below) — the 0.822 headline includes
  correct answers the raters dispute.
- Precision side, unpenalised in pass 1 scoring: 42 agency labels
  predicted, 10 not in the expected set. Most are defensible, but
  "She was pushed against the wall [by him]" predicts **actor**
  for the passive subject — a real agency error recall cannot
  see. Modality precision is clean (11 predicted, 0 extra).

Failure examples, quoted:

- "According to Sarah, he left before noon." — hearsay, predicted
  unknown. "People are saying the manager resigned yesterday." —
  hearsay, predicted unknown. "I watched him leave through the
  side gate." — firsthand, predicted unknown. The pattern set is
  small; phrasings outside it fall to unknown.
- "Obviously he took the phone." / "Undoubtedly she knew about it
  beforehand." / "Perhaps she left through the side gate." —
  certainty/possibility markers outside the modality word lists,
  missed.
- Agency "actor" is only assigned to a sentence-initial pronoun
  subject, so "Someone said he took the car" and "Maybe he took
  the phone" lose the actor label.

Inter-rater agreement, 23-segment subset:

- Raters vs constructed labels: 0.696, 0.826, 0.826.
- Pairwise rater agreement: 0.870, 0.870, 1.000. Unanimous on
  20/23.
- Engine vs constructed on the same subset: 0.826 — level with the
  two agreeing raters, on synthetic text built around its own
  patterns. Read that as a ceiling, not a result.
- Disagreement is data: all three raters labelled "He must have
  left early, given the empty desk", "Clearly the door was forced
  open", "Undoubtedly…", and "Perhaps…" as **inference**, where the
  constructed label was "unknown" (those segments were built to
  test modality, and source defaulted to unknown). The raters are
  arguably right and the dataset label is the weak point — source
  and modality blur, and pass 2 should label both dimensions on
  every segment. One rater read plain action reports ("They
  delivered the package to us", "I gave them the keys") as
  firsthand claims; the other two and the engine said unknown.

Crisis samples:

- There is **no crisis classification** in the engine, so there is
  no crisis false-negative or false-positive rate to report. The
  988/911 support pointer is unconditional: present in the crisis
  sample and the non-crisis sample alike. That is the design —
  support, not classification — and its cost is a pointer shown
  where it may not be needed.
- The deliberately short crisis sample (under 200 words) is
  rejected by the minimum-sample gate before analysis, so the
  support pointer is unreachable through the tool for exactly the
  kind of short message a person in crisis might send. The page
  copy and this report state that tension; changing the gate is an
  owner decision, not a calibration fix.

## What this does not establish

- Synthetic ground truth is not real-world performance. Segments
  were constructed around known patterns; real writing varies
  more, and these numbers will not transfer as rates.
- No false-positive rate in the wild, no calibration of confidence
  against real outcomes, no evidence about any person or group.
- Raters were AI agents, not human coders; agreement among them is
  not human inter-rater reliability.
- Agency/modality were scored as recall of expected labels only;
  spurious extra labels were not penalised in pass 1.

## Next level

- Label every dimension on every segment; add adversarial phrasings
  from outside the pattern set; score agency/modality precision as
  well as recall.
- Human raters with a written codebook, agreement reported with a
  chance-corrected statistic.
- A consented corpus protocol (explicit consent, provenance,
  counterevidence preserved, retention limits) before any real
  text is used — and never the tool's own submissions.
