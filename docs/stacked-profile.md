# Stacking the layers into a profile

> How the layers in this repo combine into a profile — and where
> they must not be collapsed into one another. A profile is assembled
> only when multiple independent layers converge. No single layer
> establishes identity, personality, or a diagnosis.

## The stack

| # | Layer | What it contributes to the profile | What it cannot establish |
| --- | --- | --- | --- |
| 1 | [Conflict spectrum](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/conflict-spectrum.md) | Conflict behavior: initiation, engagement, motivation, regulation, responsibility, termination | A fixed personality type |
| 2 | [Observing vs. inferring](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/observing-vs-inferring.md) | Inference limits: observable behavior (high confidence) vs. tendencies (low–moderate) vs. diagnosis (very low from writing alone) | Intentions, private emotions, attachment, diagnosis, whether someone is consciously manipulating someone |
| 3 | [Behavioral attribution](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/behavioral-attribution.md) | Authorship resemblance, thinking style, emotional/interpersonal signatures, cross-domain attribution (83.5% in-domain vs. 34.3% cross-domain) | Identity from similarity alone |
| 4 | [Post-translation authorship](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/post-translation-authorship.md) | What survives translation: conceptual framing, argument structure, information structure; what translation destroys; anonymization limits | That translation makes a text unattributable |
| 5 | [Forensic behavioral analysis](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/forensic-behavioral-analysis.md) | Proposed: discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, confounds | Anything, until implemented and validated — it is a proposal |
| 6 | [AI detection vs. AI stylometry](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/ai-detection-vs-ai-stylometry.md) | Which model produced a passage (Q1) and what AI contributed regardless of model (Q2); Pangram baseline; feature extraction | A single percentage as a profile |
| 7 | [Emotional forensics (EALF)](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/emotional-forensics.md) | Observable emotional expression and change from baseline; possible activation with alternatives and confidence. Includes the neuropsychological and personality-pattern comparison layer (NPD, BPD, autism, ADHD) as a sub-layer of EALF, not a separate layer | Actual emotional state, trauma history, or psychological condition; a diagnosis of any condition |

The neuropsychological comparison layer is [docs/neuropsych-patterns.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/neuropsych-patterns.md).

## Profile-formation rules

1. **Record per observation, per layer:** exact linguistic evidence, context and audience, frequency, alternative explanations, confidence level, and whether the behavior changes under criticism.
2. **Baseline, threat, recovery:** separate how someone normally communicates, how they communicate when challenged, and how they communicate after the intensity passes. One bad day does not become a permanent classification.
3. **Convergence, not addition:** a profile strengthens only when independent layers point the same way — e.g. conflict behavior, cross-domain authorship resemblance, and emotional change-from-baseline all showing the same shift. Similarities within one layer do not count twice.
4. **Keep the three questions separate:** authorship (do these texts appear to have the same author?), psychological characterization (what recurring tendencies are expressed?), identity attribution (what independently corroborated evidence connects the account to a real person?). Evidence for one does not establish the others.
5. **Emotion stays in its own layer:** EALF interacts with authorship and provenance — an AI editor, translator, or ghostwriter can shape the emotion expressed — but emotional markers are never folded into the author's identity profile. An angry passage is not a stable personality characteristic.
6. **Competing hypotheses always:** for every attribution, test shared education, common professional vocabulary, imitation, translation, templates, AI assistance, genre, topic, audience, and platform conventions.
7. **When layers conflict, the profile stays uncertain:** do not resolve a disagreement between layers by picking the one that fits the preferred conclusion. Record the conflict, lower the confidence, and say what evidence would discriminate.
8. **No diagnosis, no verdict:** the profile is a structured summary of observable patterns with confidence levels, not a personality diagnosis, a mental-health assessment, or a verdict on who someone is.
9. **Differential interpretation for neuropsych patterns:** when a pattern matches the EALF neuropsych comparison layer (NPD, BPD, autism, ADHD), record every competing explanation for it and use the layer's allowed returns — consistent with several explanations, insufficient evidence, context-dependent, or conflicting indicators — never a forced label. See [docs/neuropsych-patterns.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/neuropsych-patterns.md).
10. **Record the source of every claim:** personal experience, witnessed, hearsay, assumption, or inference — and lower the confidence accordingly. A profile built on hearsay, assumption, or a reading of silence is a profile built on sand. Silence is not an admission, a denial, consent, or evidence of emotional state. See [docs/evidence-and-silence.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/evidence-and-silence.md).

## What a finished profile looks like

For each dimension (conflict initiation, directness, hostility, defensiveness, self-positioning, cooperation, emotional expression, repair behavior — see [observing vs. inferring](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/observing-vs-inferring.md)):

* What was observed, with exact evidence
* Which layers support it, and which do not
* The source of every claim (personal experience, witnessed, hearsay, assumption, inference) — and the confidence lowered accordingly
* Baseline vs. threat vs. recovery
* Alternative explanations considered — including, for neuropsych patterns, the differential-interpretation table and the four allowed returns
* Confidence, and what would change it

That is the profile: stacked, sourced, and uncertain where the evidence is uncertain.
