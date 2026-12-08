# Harm communication: allegations, threats, and suicidal communication

> A module built around three kinds of communication, with one goal:
> early recognition and getting people help — rather than labeling
> them as dangerous or unstable.
>
> **Primary use — answered here:** this is a tool for someone to use
> when reading a concerning message: a human reader, a single message
> in context, with human review and a support-first response. It is
> **not** a system that analyzes large collections of text to identify
> people who might need help. Bulk identification would mean covertly
> monitoring people's private communications, which this module
> explicitly rejects. Research use is limited to consented,
> aggregated corpora — never covert surveillance of identifiable
> people. That rule governs this project's future research, not the
> cited studies: some of the social-media studies below (for example
> Lao et al., on Reddit posts) predate this rule, and their
> data-consent status is not discussed here.
>
> **Status: proposed, not implemented — except for one working
> piece.** No full system for this module exists in this repo. What
> follows is a design to build and test, not a working tool. The
> first working piece is
> [screenshot ingestion and the plain-language explainer](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/screenshot-ingestion-and-explainer.md):
> it ingests a screenshot record of a concerning message and explains
> it in four buckets — what was said, what is known, what is inferred,
> what remains unknown — for the human reader this module is built
> for. It does not change this module's status: the design below is
> still proposed, not implemented.

## Three kinds of communication

* **Allegations:** someone reports that another person harmed, threatened, coerced, or exploited them.
* **Threats:** someone communicates an intention, warning, or possibility of harm.
* **Suicidal communication:** someone expresses thoughts of death, self-harm, hopelessness, or an intention to die.

Verbs deserve special attention because they can communicate agency, action, intention, responsibility, and time. But the verb alone is rarely enough. The subject, object, tense, negation, modality, context, and surrounding conversation all matter.

## 1. Verbs as a forensic research dimension

| Dimension | What it helps distinguish |
| -------------- | ----------------------------------------------------------------------------- |
| Agency | Who is described as acting? |
| Action | What does the writer say happened or may happen? |
| Intentionality | Is an action described as deliberate, accidental, hypothetical, or uncertain? |
| Temporality | Is it past, ongoing, anticipated, or imminent? |
| Modality | Is it possible, intended, promised, feared, or conditional? |
| Negation | Is the person denying, retracting, or rejecting an action? |
| Causality | What does the writer say caused the event? |
| Responsibility | Who is being held accountable? |

For example, distinguish:

* "He threatened me."
* "He said he might hurt me."
* "I thought he was going to hurt me."
* "He threatened to hurt me, but later apologized."

They are not interchangeable statements. They make different claims about speech, interpretation, and events.

## 2. Three specialized research tracks

### A. Allegations: reported actions versus established facts

Study verbs that communicate:

* Physical actions: what someone says another person did.
* Coercion and control: what someone says they were pressured or forced to do.
* Sexual misconduct: reported actions, consent, refusal, and coercion.
* Threatening conduct: what someone says was communicated or done.
* Retraction and qualification: changes in the account, uncertainty, correction, or withdrawal.

A particularly important distinction is between:

* "I experienced it."
* "I believe it happened."
* "I was told it happened."
* "I witnessed it."
* "I suspect it happened."

These describe different sources of knowledge.

Do not use grammatical confidence, narrative consistency, emotional intensity, or verb choice as a lie detector. Trauma, memory, language proficiency, disability, and ordinary memory variation can all affect narratives. For how to tell personal experience from assumptions, hearsay, and inference — and what silence does and does not establish, and why odd specificity is not proof — see [Evidence and silence](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/evidence-and-silence.md).

### B. Threats: speech acts, not just violent vocabulary

Study whether communication functions as:

* A direct threat.
* An indirect threat.
* A warning about someone else's conduct.
* A prediction.
* A hypothetical statement.
* A quotation or report of someone else's words.
* A fictional or joking statement.

Also examine whether the writer communicates a real-world intention, whether a target is identifiable, and whether there is corroborating context.

A threat assessment should never be reduced to a threatening-word counter. Research in forensic linguistics specifically warns about inferring intention from how a threat sounds or is worded — see [Tompkinson (2024), *Spoken Threats from Production to Perception*, Cambridge University Press](https://doi.org/10.1017/9781009292986).

### C. Suicidal communication: expressions of distress and intent

This deserves its own clinical research track.

Study:

* Expressions of hopelessness and entrapment.
* References to death or not wanting to exist.
* First-person statements about self-harm.
* Expressions of intention or uncertainty.
* References to past attempts or current injury.
* Changes in future orientation.
* Requests for help, connection, or intervention.
* Statements that communicate perceived burdensomeness or isolation.

One particularly important distinction: passive thoughts about death, active suicidal thoughts, intent, planning, and a recent attempt are not equivalent.

A person can be in serious distress without using explicit suicide-related vocabulary. Conversely, mentioning suicide does not automatically mean someone intends to act.

## 3. Research to start with

| Research | Why it belongs |
| --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Homan et al. (2022), Linguistic features of suicidal thoughts and behaviors: A systematic review | Reviews 75 studies involving 279,032 individuals. Examines lexical, grammatical, and prosodic associations. |
| Lao et al. (2022), Analyzing Suicide Risk From Linguistic Features in Social Media | Tests linguistic features and machine-learning classification on social media posts. |
| Li et al. (2023), Detection of Suicidal Ideation in Clinical Interviews for Depression Using NLP and Machine Learning | Studies grammatical and psychological features in clinical interview responses. |
| Tompkinson (2024), Spoken Threats from Production to Perception (Cambridge University Press) | Examines how threats are produced and interpreted, including problems inferring intent. |
| 2026 systematic review, Is it possible to detect suicide risk on social media? A systematic review of psychologically informed machine learning models (*Frontiers in Psychology*, 2026; authors not supplied) | Reviews psychologically informed machine-learning models and their methodological limitations. |

Links and findings:

* [Homan et al.](https://doi.org/10.1016/j.cpr.2022.102161) — found associations between suicidal thoughts or behaviors and several linguistic features, including changes in verb usage.
* [Lao et al.](https://doi.org/10.2196/35563) — reported AUC values of approximately 0.66–0.68. That's a useful warning that linguistic signals alone have limited individual-level predictive accuracy.
* [Li et al.](https://doi.org/10.2196/50221) — explores grammatical and psychological features in clinical speech, including verb and tense-related features.
* [Tompkinson](https://doi.org/10.1017/9781009292986) — *Spoken Threats from Production to Perception*, Cambridge University Press, 2024 — useful for threat interpretation and forensic linguistics.
* [2026 systematic review](https://pmc.ncbi.nlm.nih.gov/articles/PMC13779477/) — "Is it possible to detect suicide risk on social media? A systematic review of psychologically informed machine learning models", *Frontiers in Psychology*, 2026 — highlights external-validation problems, inconsistent definitions, and high risk of bias in many studies.

## 4. How I would design the system

Not one universal risk score. Three separate pathways with different standards of evidence. (Design only — no system is built yet; see the status note at the top.)

**Allegation analysis — evidence organization**

* Separate reported facts from interpretations.
* Preserve exact wording and chronology.
* Identify uncertainty and source of knowledge.
* Avoid automated credibility judgments.

**Threat analysis — human review required**

* Identify the communicative act.
* Establish context and target, if known.
* Distinguish quotation, fantasy, warning, and expressed intent.
* Refer credible immediate concerns for professional assessment.

**Suicide-support analysis — support and intervention**

* Recognize expressions of distress.
* Encourage direct, compassionate questions.
* Prioritize connection to human support.
* Never make a negative risk prediction from the absence of warning language.

A system intended to help should optimize for timely support, not maximum detection. False positives can damage trust; false negatives can leave someone without help. It should also avoid covertly monitoring people's private communications.

## 5. What the system should do when it detects distress

Not diagnose. Not interrogate. Not produce a psychological profile.

It should help someone respond:

> "I'm glad you told me. Are you thinking about suicide or hurting yourself right now? You don't have to explain everything perfectly. I want to understand what is happening and help you find support."

Asking directly about suicide does not put the idea into someone's head. A review of 13 studies found no statistically significant increase in suicidal ideation among participants asked about suicidal thoughts — see [Dazzi et al. (2014), "Does asking about suicide and related behaviours induce suicidal ideation? What is the evidence?", *Psychological Medicine* 44(16):3361–3363, DOI: 10.1017/S0033291714001299](https://pubmed.ncbi.nlm.nih.gov/24998511/). If someone says they may act soon, has already harmed themselves, or is in immediate danger, involve emergency services or crisis professionals rather than relying on language analysis.

In the US, 988 provides suicide and crisis support by call or text. If there is immediate danger, call 911.

## 6. The research question to prioritize

Can changes in verb usage, tense, agency, modality, and first-person reference help identify when someone needs human intervention, without confusing emotional expression with actual intent?

That gives a measurable research project with a real potential benefit.

## 7. Moral outrage (outward) vs. guilt and moral injury (inward)

Do not collapse these into one moral-emotion score — see [emotional forensics](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/emotional-forensics.md). Moral outrage is directed at others: condemnation, injustice framing, responsibility attributed to someone else. Guilt is directed inward at one's own actions: self-blame, reparative language. Moral injury is also inward, but broader and more persistent: a violation of one's own values — by what one did, witnessed, or failed to prevent — with shame, loss of trust, and a disrupted sense of self. The definitions follow [Litz et al. (2009), *Clinical Psychology Review* 29(8):695–706](https://pubmed.ncbi.nlm.nih.gov/19683376/), a preliminary model with no consensus definition yet, so treat them as working definitions. In an allegation or crisis message, the direction matters — outrage accuses someone else, guilt and moral injury implicate the writer — and the competing explanations split by direction too: inward-looking language can also reflect shame, grief, or ordinary regret, while outward condemnation can reflect anger, fear, or rhetorical positioning. Record the direction, the target of blame, and the competing explanations; none of these states can be established from text alone, and moral injury is a construct, not a diagnosis.

## 8. Translation-induced emotional distortion

Compare the original and the translated account of the same allegation or crisis message. Does translation change the apparent:

* **Certainty** — hedges, modal verbs, and qualifiers gained or lost?
* **Urgency** — temporal markers, immediacy, and imminence strengthened or softened?
* **Emotional intensity** — intensifiers, evaluative language, and repetition amplified or flattened?
* **Agency** — who is described as acting, in active or passive voice, with responsibility shifted?

This is especially relevant to multilingual investigations, where the version an investigator reads may not be the version the writer wrote. A translator, editor, or AI system can shift apparent intent — and, as with [post-translation authorship](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/post-translation-authorship.md), translationese and explicitation can add or remove exactly the features this module reads as emotional signals. So: never attribute the emotion in a translated passage to the original author without comparing it against the original, and never treat the translated version as the writer's own wording. When no original is available, say so, lower the confidence, and treat the emotional reading as a reading of the translation, not of the writer. The comparison method itself is not yet specified — this section states what to compare, not how to compare it, and no worked example or threshold for when a shift matters is given yet.

## Ethical requirement

People who report abuse, make threats, or express suicidal thoughts should not be treated as interchangeable forensic subjects. The first needs to be heard and assessed fairly; the second may require a safety assessment; the third may need immediate care.

## Status

Research entries are as supplied, with DOIs and PMC IDs as given; they have not all been independently re-verified. This module sits alongside [emotional forensics](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/emotional-forensics.md) and [the stacked profile](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/stacked-profile.md), and shares their guard: no diagnosis, no verdict, and no label assigned from writing alone.
