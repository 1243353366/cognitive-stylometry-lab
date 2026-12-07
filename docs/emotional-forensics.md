# Emotional and Affective Linguistic Forensics (EALF)

> A distinct layer of the linguistic research in this repo. The
> premise is that writing can contain observable traces of emotional
> activation: changes in syntax, punctuation, word choice, narrative
> structure, attention, and interpersonal language.
>
> But there is an important distinction: you can analyze emotional
> expression and possible signs of stress from writing. You generally
> cannot establish someone's actual emotional state, trauma history,
> or psychological condition from text alone.
>
> Build this around observable indicators, competing explanations,
> and confidence levels — not a lookup table that says a particular
> word means rage or trauma.

## 1. Emotional states and their possible linguistic indicators

| Dimension | Patterns worth examining |
| ------------------------- | ----------------------------------------------------------------------------------------------------- |
| Stress | Increased correction, fragmented syntax, repetition, reduced elaboration, abrupt topic changes |
| Anger / rage | Accusatory language, intensifiers, blame attribution, hostile evaluations, escalating certainty |
| Fear | Threat-focused attention, uncertainty, danger references, anticipatory language, avoidance |
| Trauma-related expression | Intrusive recollection, disrupted chronology, avoidance, emotional detachment, repeated threat themes |
| Moral outrage | Moral condemnation, injustice framing, responsibility attribution, violations of stated values |
| Shame | Self-devaluation, concealment, defensive justification, concern about judgment |
| Grief | Loss-focused language, temporal contrasts, absence, longing, changes in emotional tone |

These are hypotheses to test, not diagnostic signatures. For example, fragmented writing can reflect stress, but it can also reflect texting habits, disability, haste, or platform constraints.

## 2. The deeper layer: measure change from baseline

This is probably the most valuable addition to the framework.

A person who normally writes in short, blunt sentences may not be stressed when doing so. Another person might show a substantial change in sentence structure, elaboration, or emotional vocabulary under pressure.

Compare:

* Baseline writing
* Writing during a stressful period
* Writing after the event
* Writing when discussing emotionally neutral subjects

Look for changes in several independent features rather than isolated words.

For example:

**Illustrative within-author comparison**

BASELINE

"I disagree with the decision. The evidence doesn't support it."

POSSIBLE ACTIVATION

"I've explained this three times. Nobody is actually addressing the evidence. Why does this keep happening?"

Observable changes

* More repetition
* More interpersonal attribution
* More rhetorical questioning
* Increased frustration language

Interpretation: possible frustration or heightened activation, not proof of rage.

## 3. Add a distinction between emotional states

Don't collapse these into one negative-emotion score.

* **Anger:** perceived obstruction, blame, confrontation.
* **Fear:** perceived threat, uncertainty, anticipated harm.
* **Moral outrage:** perceived violation of a moral standard, injustice, responsibility.
* **Trauma-related distress:** potentially persistent patterns involving intrusion, avoidance, altered threat perception, or disrupted recollection.
* **Stress:** cognitive or emotional strain that may occur without any of the above.

Moral outrage deserves its own category. Research on moral-emotional language shows that moral and emotional content can influence how information spreads through social networks. [Brady et al. (2017), "Emotion shapes the diffusion of moralized content in social networks," *PNAS* 114(28):7313–7318, DOI: 10.1073/pnas.1618923114.](https://pubmed.ncbi.nlm.nih.gov/28652356/) In that study, moral-emotional words increased diffusion by about 20% per word in the abstract's headline finding, with the effect stronger within ideological groups than between them.

### Moral outrage (outward) vs. guilt and moral injury (inward)

Do not collapse these into one moral-emotion score. They point in opposite directions, and confusing them misreads the writer's position entirely.

| Direction | State | What it centers on | Linguistic patterns worth examining |
| --- | --- | --- | --- |
| Outward | Moral outrage | Another person's wrongdoing | Moral condemnation, injustice framing, responsibility attributed to others, calls for accountability |
| Inward | Guilt | One's own wrongdoing | Self-blame, reparative language, concern about one's own actions, attempts to make amends |
| Inward | Moral injury | A violation of one's own values, often by what one did, witnessed, or failed to prevent | Shame, loss of trust, persistent distress, disrupted sense of self, avoidance of reminders |

Guilt and moral injury are not the same thing: guilt is tied to a specific act and can motivate repair; moral injury is a broader, more persistent disruption after a value violation, and it is a construct, not a diagnosis. The definitions here follow [Litz et al. (2009), "Moral injury and moral repair in war veterans: A preliminary model and intervention strategy," *Clinical Psychology Review* 29(8):695–706](https://pubmed.ncbi.nlm.nih.gov/19683376/) — moral injury as the lasting distress that can follow perpetrating, failing to prevent, or bearing witness to acts that transgress deeply held moral beliefs and expectations, with guilt and shame as hallmark responses. Note that Litz et al. called their model preliminary, and there is still no consensus definition of moral injury, so treat these as working definitions, not settled diagnostic categories. Neither can be established from text alone — the same inward-looking language can also reflect shame, grief, or ordinary regret, and the same outward condemnation can reflect anger, fear, or rhetorical positioning. Record the direction (outward vs. inward), the target of blame, and the competing explanations, as with every other EALF dimension.

## 4. Research foundations

One particularly relevant paper:

[Quillivic et al. (2025), "Linguistic markers for identifying post-traumatic stress disorder and associated symptoms: a systematic literature review."](https://pubmed.ncbi.nlm.nih.gov/40411747/) *Journal of the American Medical Informatics Association* 32(8):1350–1363. DOI: 10.1093/jamia/ocaf075.

It reviewed 58 studies and examined pronouns, emotional valence, cognitive-processing words, narrative length, discourse organization, temporal orientation, and other linguistic features.

The pooled classification performance was promising (pooled area under the curve 0.81), but the authors identified substantial heterogeneity and publication bias. Only eight studies had low risk of bias.

That is a useful warning against treating emotional forensics as psychological diagnosis.

## 5. What the research module is

**Emotional and Affective Linguistic Forensics (EALF)**

Its output should distinguish:

* Observable emotional expression.
* Possible underlying emotional activation.
* Changes relative to an established baseline.
* Potential cognitive or narrative disruption.
* Alternative explanations.
* Confidence and uncertainty.

One further distinction matters for the larger authorship project: emotional expression can be influenced by an AI editor, translator, or ghostwriter. You should not automatically attribute the emotion expressed in a passage to the person who originally composed it.

## Recommendation

Make emotional forensics a separate analytical layer that interacts with authorship and provenance analysis, rather than folding emotional markers into the author's identity profile. That prevents an angry passage from being mistaken for a stable personality characteristic.

### Comparison layer

EALF's §5 output list applies unchanged to the comparison layer in [Neuropsychological and Personality-Associated Linguistic Variation](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/neuropsych-patterns.md) (NPD, BPD, autism, ADHD): observable expression, possible activation, change from baseline, cognitive or narrative disruption, alternative explanations, and confidence and uncertainty — plus differential interpretation, so a pattern is reported with every competing explanation and the system may return consistent with several explanations, insufficient evidence, context-dependent, or conflicting indicators instead of forcing a label.

See [the stacked profile](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/stacked-profile.md) for how EALF sits alongside the other layers without collapsing into a diagnosis. For pattern-matching across NPD, BPD, autism, and ADHD — as population-associated patterns, never a diagnosis — see [Neuropsychological and Personality-Associated Linguistic Variation](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/neuropsych-patterns.md). For allegations, threats, and suicidal communication — three separate pathways, support-first, no universal risk score — see [Harm communication](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/harm-communication.md).
