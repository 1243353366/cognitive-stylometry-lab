# Neuropsychological and Personality-Associated Linguistic Variation

> A comparison layer for [emotional forensics (EALF)](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/emotional-forensics.md), covering narcissistic personality disorder (NPD), borderline personality disorder (BPD), autism, and ADHD.
>
> Methodological distinction: this compares linguistic patterns associated with populations or reported experiences — not diagnosing an individual from their writing. These conditions overlap considerably, and none has a unique linguistic fingerprint.
>
> **Status: proposed and unvalidated.** There is no cohort, no dataset, no base rate, and no code in this repo for this layer, and the pattern associations below have no primary sources supplied. Treat them as research dimensions to investigate, not established findings.

## 1. Patterns worth investigating

| Area | Linguistic or communication patterns to study |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| NPD | Self-enhancement, status sensitivity, entitlement language, externalization of blame, responses to criticism |
| BPD | Rejection sensitivity, relationship instability in narratives, emotional intensity, rapid shifts in interpersonal evaluations, abandonment concerns |
| Autism | Explicit versus implicit communication, literal interpretation, pragmatic differences, topic continuity, detail density |
| ADHD | Discourse organization, topic switching, repetition, self-correction, temporal sequencing, impulsive language production |

These are research dimensions, not defining characteristics. For instance, autistic people can be highly indirect, people with BPD can communicate very consistently, and people with NPD can show substantial empathy.

## 2. Separate the constructs

Do not treat these four as equivalent categories.

**Personality pathology**

* **NPD:** personality functioning, self-esteem regulation, interpersonal functioning.
* **BPD:** emotion regulation, identity disturbance, interpersonal instability, impulsivity.

**Neurodevelopmental conditions**

* **Autism:** social communication, restricted or repetitive patterns, sensory and behavioral differences.
* **ADHD:** attention regulation, executive functioning, impulsivity and activity regulation.

The distinction matters because a shared observable feature can have very different explanations.

For example, abrupt changes in a conversation could reflect:

* ADHD-related attentional shifts.
* Emotional activation.
* A change in perceived relevance.
* Deliberate rhetorical emphasis.
* Ordinary conversational behavior.

The text alone usually cannot distinguish these reliably.

## 3. Add differential interpretation

This is where the forensic framework becomes more rigorous.

| Observed feature | Possible explanations |
| ---------------------------- | ---------------------------------------------------------------------------------- |
| Intense emotional language | Anger, distress, rhetorical style, BPD-associated emotional dysregulation |
| Strong reaction to criticism | Shame, threat perception, NPD-associated vulnerability, ordinary defensiveness |
| Literal interpretation | Communication preference, autism-associated processing, unfamiliarity with context |
| Disorganized narrative | Stress, ADHD-associated executive difficulties, haste, intoxication, editing |
| Repeated reassurance seeking | Anxiety, relationship uncertainty, situational distress |
| Abrupt interpersonal shifts | Conflict escalation, emotional activation, context changes |

Notice that the same observation can have multiple explanations. That's not a weakness in the model; it's a central forensic limitation.

## 4. Research architecture

Call this:

**Neuropsychological and Personality-Associated Linguistic Variation**

Include these subcategories:

* Emotional regulation and expression.
* Executive-function-related discourse variation.
* Social-pragmatic communication.
* Self-concept and interpersonal representation.
* Rejection, criticism, and threat responses.
* Narrative organization and temporal sequencing.
* Contextual and situational confounds.

For validation, compare clinically characterized research cohorts with appropriately matched controls, using consented data and established clinical assessments. Don't use detector scores as diagnostic evidence.

## 5. The most important limitation

A person can have more than one of these conditions. Autism and ADHD frequently co-occur; BPD and ADHD can also overlap in emotional dysregulation and impulsivity. Personality traits are dimensional, too.

Consequently, a text analysis system should be allowed to return:

* Consistent with several possible explanations.
* Insufficient evidence.
* Context-dependent.
* Conflicting indicators.

It should not force a diagnostic label.

## Research questions

Two different questions, of very different difficulty:

* **Question 1 (primary):** Can writing reveal observable behavioral patterns associated with these conditions? — the pattern-matching question this layer is built for.
* **Question 2 (exploratory, much harder):** Can writing distinguish the conditions from one another? — substantially less established, and not a goal to force. Overlapping features, co-occurrence, and dimensional traits mean a forced distinction would overstate what the evidence supports.

This layer therefore reports patterns and their competing explanations, never a label. See [the stacked profile](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/stacked-profile.md): EALF and this layer sit alongside authorship and provenance, and a profile stays uncertain where the evidence is uncertain.

## Sources / status

No primary sources were supplied for the pattern associations in §1, the construct domains in §2, or the differential-interpretation mappings in §3. They are research dimensions proposed in the brief, not verified findings.

One claim is anchored: autism and ADHD frequently co-occur. A 2021 meta-analysis of 63 studies found a pooled ADHD prevalence of 38.5% current and 40.2% lifetime among autistic individuals, with rates varying widely by sample — see Rong et al. (2021), "Prevalence of attention-deficit/hyperactivity disorder in individuals with autism spectrum disorder: a meta-analysis," *Research in Autism Spectrum Disorders* 83:101759, DOI: [10.1016/j.rasd.2021.101759](https://doi.org/10.1016/j.rasd.2021.101759). (An earlier draft of this doc quoted 28% for Rong et al.; that figure belongs to a different meta-analysis, not Rong's — corrected after review.) The BPD–ADHD overlap claim in §5 is not separately sourced.

Validation would require clinically characterized cohorts with matched controls, consented data, and established clinical assessments — none of which exists in this repo yet.

The supporting literature is collected in [the reading list](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/reading-list.md): clinical research, linguistic and communication research, and findings on stigma and diagnostic bias — with the explicit prohibition on assigning any of these labels from writing alone without clinical assessment.
