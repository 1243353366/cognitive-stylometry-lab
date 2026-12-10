# Genre calibration (Layer 0)

Synthetic samples only, ground truth by construction. No real
user submissions were used, and none ever will be. Dataset:
`calibration/genre-dataset.json` (64 samples, 8 per genre:
narrative, testimony, policy, procedure, instruction, argument,
research, reflection). Runner:
`calibration/run_genre_calibration.py`. Samples are short
(24–38 words), shorter than the 200-word analysis
minimum, so this measures the classifier on hard, thin input —
not on the samples the live tool accepts.

## Results

- Genre accuracy **0.469** (30/64). Majority-class baseline
  0.125.
- Family accuracy **0.641** (account / directive / exposition /
  reflection).
- Per genre: instruction 6/8, policy 6/8, procedure 6/8,
  reflection 6/8, narrative 4/8, testimony 2/8, argument 0/8,
  research 0/8.
- Main confusions: testimony read as narrative (6), research
  read as narrative (6), argument read as policy (5), narrative
  read as procedure (3).
- Miss direction: directive read as account (gates fail open,
  source/agency readings applied to a directive) 1 time;
  account read as directive (readings wrongly suppressed)
  4 times.

## Blind raters

Two blind AI raters (not human inter-rater reliability)
labelled a shuffled 24-sample subset with neutralised ids:
23/24 and 24/24 against constructed truth, agreeing with each
other 23/24. Raw labels: `calibration/genre-raters.json`.
Readers find genre easy; the weighted rule set does not. The
gap is the finding.

## What this means

Layer 0 is a weighted rule set over surface form, not a
validated classifier, and now it has a number saying so.
Exposition (argument/research) is effectively undetected at
this length, and testimony/narrative separation is weak.
Genre gates therefore fail open by design and every output
states genre is a property of the text, not the writer. Do not
quote the family number without the genre number.
