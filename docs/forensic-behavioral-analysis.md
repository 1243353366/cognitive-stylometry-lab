# Forensic behavioral analysis layer (proposed)

> A proposed layer for the cross-platform authorship attribution,
> cognitive stylometry, and cross-lingual text analysis research in
> this repo — proposed, not implemented, and not validated. Nothing
> in the repo implements any of the 8 items below: there is no code,
> no procedure, no threshold, no calibration method, and no decision
> rule here, only a table of what each addition would examine and its
> claimed value. No sources were supplied with this proposal, so the
> "forensic value" column states claimed value, not measured
> efficacy. Its key job is to distinguish what a text can establish
> from what an investigator might be tempted to infer. Decorative
> images from the source material were omitted.

## Recommended additions

| Addition | What it examines | Forensic value |
| ------------------------------------------ | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| 1. Discourse-pattern analysis | Argument structure, causal reasoning, sequencing, qualification, topic transitions | Compares recurring ways of organizing information |
| 2. Pragmatic fingerprinting | How someone makes requests, disagrees, hedges, challenges, repairs misunderstandings | Captures communication habits beyond vocabulary |
| 3. Revision history and provenance | Drafts, edits, timestamps, translation stages, editorial intervention | Helps distinguish original authorship from later modification |
| 4. Cross-platform behavioral consistency | Differences in register, audience adaptation, formality, and interaction patterns | Tests whether apparent stylistic consistency survives platform changes |
| 5. Collaborative authorship detection | Multiple contributors, editors, translators, AI-assisted passages | Aims to prevent treating a composite text as one author's work |
| 6. Temporal drift analysis | Changes in language and discourse patterns over time | Tests whether an apparent author profile remains stable |
| 7. Uncertainty and evidentiary calibration | Alternative explanations, false-match rates, confidence intervals, independent corroboration | Aims to prevent overstating attribution |
| 8. Contextual confound analysis | Genre, topic, audience, platform conventions, emotional state | Separates author characteristics from situational effects |

## Three additions to prioritize

### A. Forensic provenance reconstruction

Track the distinction between author, translator, editor, paraphraser, and generative AI contribution. Treat authorship as a potentially multi-stage process.

### B. Behavioral and pragmatic consistency

Examine whether a person's interaction patterns remain recognizable across different contexts, rather than assuming that vocabulary alone identifies them.

### C. Competing-hypothesis testing

Compare the authorship hypothesis against alternatives: shared education, common professional vocabulary, imitation, translation, templates, and AI assistance.

## Forensic limitations

This is particularly important if the research is framed around law enforcement or intelligence applications.

Explicitly distinguish:

* **Authorship attribution:** Who likely produced the text?
* **Author profiling:** What linguistic tendencies are observable?
* **Identity attribution:** Can the author be linked to a real person?
* **Provenance analysis:** How was the text produced and transformed?
* **Behavioral interpretation:** What interaction patterns are supported by the evidence?

These are separate propositions. Evidence supporting one does not automatically establish the others.

Also include validation against known-author datasets, blind testing, base-rate analysis, false-positive rates, and independent corroboration.

## Research principle

A linguistic pattern is evidence of a pattern, not automatically evidence of a person.

That distinction makes the work considerably more defensible — and it is the same line the rest of this repo draws: see [observing vs. inferring](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/observing-vs-inferring.md) and [behavioral attribution](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/behavioral-attribution.md), where authorship, psychological characterization, and identity attribution are kept as separate analytical outputs.

## Terminology note

"False-match rate" (item 7) and "false-positive rate" (validation, below) are used distinctly here, and neither is measured anywhere in this repo: a false match is different authors incorrectly linked; a false positive is non-target text incorrectly flagged. These are the author's stipulations, not sourced standard definitions, and "non-target text incorrectly flagged" is vague. "Confidence intervals" (item 7) is named with no method supplied for producing one.

## Status / sources

Proposed, not implemented, not validated. No external sources were supplied with this proposal, and no known-author dataset, base rate, or false-positive rate is supplied anywhere in the repo. The forensic-value claims in the table above are unvalidated recommendations, inherited from the source proposal — which is why this doc carries the status label at the top instead of presenting them as established findings. This matters most because the doc frames itself for law-enforcement / intelligence applications.
