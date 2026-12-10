# Calibration pass 2 — synthetic samples

Pass 2 fixes the dataset weakness pass 1's blind raters exposed and
makes the test harder. Still **calibration on synthetic samples**,
not validation of real-world performance. Boundary unchanged:
synthetic only, ground truth by construction, **no real user
submissions are used in calibration, ever.**

## What changed from pass 1

- Four modality segments (seg-19, seg-31, seg-33, seg-35) whose
  source label had defaulted to "unknown" are relabelled
  "inference" — all three pass-1 blind raters read them as
  inference, and they were right. The pass-1 headline included
  correct answers the raters disputed.
- Fifteen new adversarial/thin segments (seg-46 to seg-60): idiom
  hearsay ("Word is…", "mentioned"), firsthand without pattern
  verbs ("standing there", "watched"), inference markers outside
  the pattern set ("seems", "might", "obviously"), nested hearsay
  over a firsthand claim, plain action/passive reports.
- 60 segments + 3 whole samples. Runner unchanged and
  deterministic: `python3 calibration/run_calibration.py`.

## Numbers

Engine vs constructed labels, 60 segments:

- Source attribution accuracy **0.650** (39/60), down from pass 1's
  0.822 (37/45). The drop is the correction working: disputed
  labels fixed and harder phrasings added. The lower number is
  the honest one.
  - Firsthand 5/10. Hearsay 7/14. Inference 3/12. Unknown 24/24.
  - Every miss (21) is a false negative into "unknown";
    **false positives: 0**. The engine under-claims; it never
    upgrades a claim it cannot see.
- Baseline context: always answering "unknown" scores 24/60 =
  0.400. On the 36 claimed-source segments, accuracy is
  15/36 = **0.417**.
- Agency recall **0.776** (38/49). Modality recall **0.789**
  (15/19). Recall only; precision still unpenalised (pass-1
  review measured agency precision by hand; automating it is
  future work).

Blind raters, 19-segment pass-2 subset (the 4 relabelled + 15
new), source only, raw labels in `calibration/raters-pass-2.json`:

- Unanimous on 19/19; pairwise agreement 1.000; each rater vs
  constructed labels 1.000. The relabels are confirmed and the
  new segments' ground truth is not in dispute.
- Raters are AI agents, not human coders; agreement among them is
  not human inter-rater reliability. Engine accuracy on the same
  subset is 6/19 (0.316), far below the raters — the gap is the pattern set's
  coverage, and it is reported, not hidden.

Crisis samples: no crisis classification exists, so no
false-positive/negative rate. The 988/911 pointer is
unconditional in analysis, and since 2026-12-10 the under-200
rejection also carries it, closing the pass-1 tension where a
short crisis message was rejected before any support line.

## What this does not establish

- Synthetic ground truth is not real-world performance; these
  numbers will not transfer as rates.
- No false-positive rate in the wild, no confidence calibration
  against real outcomes, no evidence about any person or group.
- Agency/modality precision is not scored by the runner yet.

## Next level

- Score agency/modality precision in the runner; label every
  dimension on every segment.
- Human raters with a written codebook and a chance-corrected
  statistic.
- A consented corpus protocol before any real text is used —
  never the tool's own submissions.
