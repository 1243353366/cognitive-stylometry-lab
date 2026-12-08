# Forensic linguistic analysis of allegation provenance and narrative construction

> This is where the research starts becoming more interesting. Three
> things that are usually studied separately are connected here:
>
> * Stylometry: How does someone characteristically express information?
> * Reality/source monitoring: Where does the information in their account supposedly originate?
> * Action-verb analysis: How do they represent actions, agency, responsibility, and intent?
>
> The combined subject could be called forensic linguistic analysis
> of allegation provenance and narrative construction.

## Why this was built — in plain words

I'm curious about how people think. Lexical choices, grammatical
structures, and action verbs provide observable evidence about how a
person constructs and communicates an account. Their relationship to
stable individual characteristics and emotional states must be
established empirically.

When someone tells you something happened, they don't just hand you
the facts. They choose which words to use, who did what, how sure
they sound, and where they say they learned it. Those choices leave
a pattern. This project reads that pattern: how the account is told,
where the information supposedly came from, and how actions and
responsibility are described.

It does not read whether the account is true. A confident story can
be wrong, and a hesitant story can be right. What it does is keep
the telling separate from the truth of the telling, so the telling
itself can be studied honestly.

One thing to be clear about: stylometry is already a whole
established thing. The way people characteristically use words has
been studied for decades — see Pennebaker, Mehl & Niederhoffer
(2003), a review of earlier text-analysis work. The other sources in
§6 below cover the other two layers, not the history of stylometry.
This project does not invent stylometry. What this project adds is
combining it with source monitoring and action-verb analysis, so the
three are read together instead of separately: how someone usually
writes, where they say their information came from, and how they
describe what happened. That combination is the proposal here, not
an established finding.

## Who this is for

Five ordinary use cases, not niche intelligence problems:

1. **Someone receives an alarming allegation** and needs to separate
   firsthand information from hearsay.
2. **Someone is trying to understand how a rumor changed as it
   spread.**
3. **Someone receives a threatening message** and needs to preserve
   its context without jumping to conclusions.
4. **Someone is supporting a person in crisis** and needs to
   distinguish what that person explicitly communicated from what an
   observer inferred.
5. **Someone is trying to understand why two people remember the
   same event differently.**

The central principle of this project is:

> Help people understand what was said, what is known, what is inferred, and what remains unknown.

Every output sorts into four buckets — **said / known / inferred /
unknown** — and the three layers below exist to serve those buckets.
The public-facing output renders them as seven sections: Original
statement, Action structure, Information source, Evidence, Narrative
changes, Uncertainty, Next steps.

The crisis-support use is covered in depth in the
[harm-communication doc](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/harm-communication.md),
which is a reader-side support tool, not a bulk identification
system; this doc builds on it. Screenshot ingestion and a
plain-language explainer that renders the seven sections are in
[docs/screenshot-ingestion-and-explainer.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/screenshot-ingestion-and-explainer.md).

What this will never do — a hard guardrail, on the same level as no
diagnosis, no verdict, and no credibility assignment: never a
credibility score, never a lie / danger / mental-illness /
trustworthiness classification, or anything that functions as one
under another name. A person with fragmented writing might be
telling the truth; a polished person might be fabricating. Someone
in crisis needs human support, not a linguistic classification. The
tool improves the quality of human judgment; it does not replace it.

## 1. Connect the three research layers

### Layer 1 — Stylometric baseline

Establish the person's ordinary linguistic habits.

* Sentence length and syntactic complexity
* Lexical diversity and recurring phrases
* Function words and grammatical patterns
* Typical verb choices and tense
* Hedging, certainty, and qualification

### Layer 2 — Narrative and source monitoring

Examine how the account represents the origin of information.

* Firsthand observation
* Hearsay
* Inference
* Recollection after discussion
* Unknown or mixed source

### Layer 3 — Action and agency analysis

Examine how the allegation describes what happened.

* Who performed the action?
* Who received or experienced it?
* Was it intentional, accidental, or uncertain?
* Is it described as completed, ongoing, or anticipated?
* Is responsibility assigned, denied, or left ambiguous?

## 2. Action verbs: the important distinction

Don't just count verbs. Classify their semantic roles.

| Verb category | Examples | What to examine |
| --------------- | ---------------------------- | -------------------------------------- |
| Physical action | grabbed, struck, followed | Reported observable conduct |
| Communication | said, texted, threatened | Speech acts and communication |
| Mental state | believed, knew, suspected | Claims about internal states |
| Causation | caused, forced, prevented | Attribution of responsibility |
| Movement | entered, left, approached | Event sequencing |
| Intentionality | planned, intended, attempted | Whether intent is asserted or inferred |
| Perception | saw, heard, noticed | Claims of firsthand experience |
| Epistemic | learned, discovered, heard | Claimed source of knowledge |

A particularly important distinction:

* "I saw him take the phone."
* "I heard that he took the phone."
* "I thought he took the phone."
* "Someone told me he took the phone."

The central event is nominally the same. The epistemic source is different.

The model should preserve that distinction rather than flattening everything into an allegation of theft.

## 3. Connect verbs to reality monitoring

A feature matrix:

| Feature | Linguistic observation | Research interpretation |
| --------------------- | ---------------------------- | --------------------------------------- |
| Perceptual verbs | saw, heard, felt | Claimed sensory access |
| Communication verbs | told, mentioned, repeated | Reported transmission |
| Cognitive verbs | thought, assumed, realized | Interpretation or recollection |
| Evidential qualifiers | apparently, reportedly | Explicit uncertainty or source distance |
| Agency verbs | forced, allowed, caused | Responsibility attribution |
| Temporal verbs | began, continued, stopped | Event sequencing |
| Revision markers | actually, correction, I mean | Account revision |

Important: these are reported linguistic features, not proof of memory origin. A person can say "I saw" inaccurately, and someone can truthfully describe an event without using sensory verbs.

Note on the two taxonomies: the categories overlap by design and are classified by function in context, not by word form alone. §2 classifies verbs by semantic role (what the verb does in the sentence); §3 classifies the same verbs by what they signal about reality monitoring (what the verb claims about the source of the information). So "heard" can be a perception claim ("I heard the door") or an epistemic-source claim ("I heard that he took the phone") depending on its use, and "forced" / "caused" can be both a causation verb and an agency verb. Double-counting is expected — the tables answer different questions about the same words.

## 4. The stylometric control

This is the part that should not be skipped.

Suppose someone normally writes:

> I think he probably did something like that, but I'm not entirely sure.

During an allegation, they write:

> He deliberately entered the room, took the phone, and threatened her.

You might observe:

* Increased certainty.
* More direct agency assignment.
* Fewer qualifications.
* More action verbs.
* Greater specificity.

But don't automatically interpret this as deception or fabrication.

Possible explanations include:

* A genuinely different emotional state.
* Different audience or writing purpose.
* Access to additional information.
* Editing or assistance.
* A change in confidence.
* Deliberate rhetorical presentation.

The comparison needs to be within-person, across comparable writing conditions.

## 5. An experimental design

Proposed study: Linguistic structure and allegation provenance

Independent variables:

* Source: firsthand, hearsay, inference, or mixed.
* Transformation: original account versus retelling.
* Time: immediate versus delayed account.
* Language: original language versus translated account.

Measured variables:

* Action-verb categories
* Agency assignment
* Tense and aspect
* Epistemic modality
* Source attribution
* Specificity and verifiability
* Stylometric distance from baseline

Outcomes:

* How much source information survives retelling?
* Does certainty change?
* Does agency shift?
* Which details become more or less specific?
* Does translation alter the apparent level of certainty?

Use consented, controlled narratives with known source conditions. Don't use the results to assign individual credibility or diagnose people.

## 6. Academic literature to connect the fields

These are useful starting points:

* Johnson, Hashtroudi & Lindsay (1993), "Source Monitoring." DOI: [10.1037/0033-2909.114.1.3](https://doi.org/10.1037/0033-2909.114.1.3) — source attribution and memory. (Verified live against PsycNet in the Reality Monitoring review.)
* Pennebaker, Mehl & Niederhoffer (2003), "Psychological Aspects of Natural Language Use." DOI: [10.1146/annurev.psych.54.101601.145041](https://doi.org/10.1146/annurev.psych.54.101601.145041) — language as behavioral data. (*Annual Review of Psychology*, 54:547–577, PMID 12185209, verified live.)
* Semino (2008), *Metaphor in Discourse*. — how language frames agency, events, and responsibility. (Book, as supplied.)
* Halliday & Matthiessen (2014), *Halliday's Introduction to Functional Grammar*. — transitivity, process types, participants, and circumstances. (Book, as supplied.)
* Gibbons (2003), *Forensic Linguistics: An Introduction to Language in the Justice System*. — linguistic evidence in legal contexts. (Book, as supplied.)

## The bigger idea: narrative agency drift

One more construct: **narrative agency drift**.

This means tracking how the representation of an event changes as it is retold:

* Who becomes the grammatical actor?
* Who becomes the recipient?
* Does an uncertain action become intentional?
* Does an inference become a claimed observation?
* Does an allegation acquire details absent from the original account?

This is not a deception detector. It's a way to document how claims evolve and where their evidentiary foundations may have changed.

## Overarching research question

Can stylometric baselines, source-monitoring language, and action-verb/agency analysis jointly characterize how allegations are constructed and transformed, while distinguishing linguistic change from changes in underlying evidence?

That's a coherent research program rather than three unrelated feature-extraction projects.

## How this fits the rest of the framework

* It combines [allegation structure and evidentiary specificity](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/allegation-specificity.md) (the evidentiary quality of the allegation) with [evidence and silence](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/evidence-and-silence.md) (source of knowledge) and the Reality Monitoring / Source Monitoring sources in the allegation-specificity doc.
* It is a research program, not a tool: no implementation, no dataset, no baseline corpus is supplied here.
* On layers: the three layers here (stylometric baseline, narrative/source monitoring, action-verb/agency analysis) are an analytical program that cuts across the seven layers of the [stacked profile](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/stacked-profile.md) — they are not additional stack layers, and they do not renumber it. The stacked profile is the profile-formation structure; this doc is how three of its inputs are analyzed together.

## Status

Proposed, not validated. No dataset, base rate, or false-positive rate is supplied, and none of this is a lie detector or a credibility test.

## Further reading

Thirty sources, ordered from fundamental to out-of-scope-but-related.
Each entry says which tier it sits in — **Foundational** (the
backbone this method stands on), **Supporting** (work this method or
the wider framework directly uses), or **Related background**
(informed the thinking but is not part of the method). Each entry was
checked against its DOI, publisher page, or PMC/PsycNet record, and
titles and author initials were corrected after review — the first
draft had the wrong title for entry 19 and wrong initials in six
entries, all fixed here.

### Foundational

1. Johnson, M. K., & Raye, C. L. (1981). Reality monitoring. *Psychological Review*, 88(1), 67–85. DOI: [10.1037/0033-295X.88.1.67](https://doi.org/10.1037/0033-295X.88.1.67) — **Foundational.** The theory the whole source-monitoring layer rests on: how people distinguish memories of perceived events from internally generated ones.
2. Johnson, M. K., Hashtroudi, S., & Lindsay, D. S. (1993). Source monitoring. *Psychological Bulletin*, 114(1), 3–28. DOI: [10.1037/0033-2909.114.1.3](https://doi.org/10.1037/0033-2909.114.1.3) — **Foundational.** The expansion from reality monitoring to remembering where information came from: firsthand, another person, imagination, or elsewhere.
3. Johnson, M. K. (1988). Reality monitoring: An experimental phenomenological approach. *Journal of Experimental Psychology: General*, 117, 390–394. — **Foundational.** The bridge from the 1981 theory to experimental work on the qualitative characteristics of remembered experiences.
4. Johnson, M. K. (1997). Source monitoring and memory distortion. *Philosophical Transactions of the Royal Society B*, 352, 1733–1745. DOI: [10.1098/rstb.1997.0156](https://doi.org/10.1098/rstb.1997.0156) — **Foundational.** The most directly relevant paper for rumor research: confusion between what was witnessed, inferred, suggested, imagined, and heard repeated.
5. Johnson, M. K., Foley, M. A., Suengas, A. G., & Raye, C. L. (1988). Phenomenal characteristics of memories for perceived and imagined autobiographical events. *Journal of Experimental Psychology: General*, 117(4), 371–376. DOI: [10.1037/0096-3445.117.4.371](https://doi.org/10.1037/0096-3445.117.4.371) — **Foundational.** Perceptual details, contextual details, and supporting memories — the features that make a detailed allegation worth examining.
6. Suengas, A. G., & Johnson, M. K. (1988). Qualitative effects of rehearsal on memories for perceived and imagined complex events. *Journal of Experimental Psychology: General*, 117, 377–389. — **Foundational.** Rehearsal changes the qualitative characteristics of memories — the reason repeated retelling changes the material being analyzed.
7. Johnson, M. K., Kahan, T. L., & Raye, C. L. (1984). Dreams and reality monitoring. *Journal of Experimental Psychology: General*, 113, 329–344. DOI: [10.1037/0096-3445.113.3.329](https://doi.org/10.1037/0096-3445.113.3.329) — **Foundational.** People can confuse memories of dreams, reported experiences, and imagined material — the confusion the source layer is built to track.
8. Pennebaker, J. W., Mehl, M. R., & Niederhoffer, K. G. (2003). Psychological aspects of natural language use: Our words, our selves. *Annual Review of Psychology*, 54, 547–577. DOI: [10.1146/annurev.psych.54.101601.145041](https://doi.org/10.1146/annurev.psych.54.101601.145041) — **Foundational.** The stylometry backbone: word use as behavioral data, and function words as markers of emotional state, social identity, and cognitive style.
9. Halliday, M. A. K., & Matthiessen, C. M. I. M. (2014). *Halliday's Introduction to Functional Grammar* (4th ed.). Routledge. — **Foundational.** Transitivity, process types, participants, and circumstances — the grammar behind the action-verb/agency analysis.
10. Semino, E. (2008). *Metaphor in Discourse*. Cambridge University Press. — **Foundational.** How language frames agency, events, and responsibility — the framing layer under the verb analysis.
11. Gibbons, J. (2003). *Forensic Linguistics: An Introduction to Language in the Justice System*. Blackwell. — **Foundational.** Linguistic evidence in legal contexts — the forensic setting this work is aimed at.
12. Loftus, E. F. (2017). Eavesdropping on memory. *Annual Review of Psychology*, 68, 1–18. DOI: [10.1146/annurev-psych-010416-044138](https://doi.org/10.1146/annurev-psych-010416-044138) — **Foundational.** How post-event information becomes incorporated into memory — the mechanism behind retelling distortion.

### Supporting

13. Oberlader, V. A., Naefgen, C., Koppehele-Gossel, J., Quinten, L., Banse, R., & Schmidt, A. F. (2016). Validity of content-based techniques to distinguish true and fabricated statements: A meta-analysis. *Law and Human Behavior*, 40(4), 440–457. DOI: [10.1037/lhb0000193](https://doi.org/10.1037/lhb0000193) — **Supporting.** The CBCA / Reality Monitoring evidence base for the allegation-specificity analysis (corrected figures: 55 studies, g = 0.98, I² = 91.71%).
14. Peace, K. A., Shudra, R. D., Forrester, D. L., Kasper, R., Harder, J., & Porter, S. (2015). Tall tales across time: Narrative analysis of true and false allegations. *Journal of Investigative Psychology and Offender Profiling*, 12, 171–184 (published online 17 June 2014). DOI: [10.1002/jip.1421](https://doi.org/10.1002/jip.1421) — **Supporting.** 147 sets of allegation statements across retellings — the narrative-change evidence for genealogy and certainty inflation.
15. Johnson, M. K., Kounios, J., & Reeder, J. A. (1994). Time-course studies of reality monitoring and recognition. *Journal of Experimental Psychology: Learning, Memory, and Cognition*, 20(6), 1409–1419. DOI: [10.1037/0278-7393.20.6.1409](https://doi.org/10.1037/0278-7393.20.6.1409) — **Supporting.** How source judgments develop over time and differ from simple recognition.
16. Johnson, M. K., & Suengas, A. G. (1989). Reality monitoring judgments of other people's memories. *Bulletin of the Psychonomic Society*, 27(2), 107–110. DOI: [10.3758/BF03329910](https://doi.org/10.3758/BF03329910) — **Supporting.** How observers judge whether someone else's description comes from perception or imagination, and how rehearsal influences those judgments.
17. Litz, B. T., Stein, N., Delaney, E., Lebowitz, L., Nash, W. P., Silva, C., & Maguen, S. (2009). Moral injury and moral repair in war veterans: A preliminary model and intervention strategy. *Clinical Psychology Review*, 29(8), 695–706. PMID: [19683376](https://pubmed.ncbi.nlm.nih.gov/19683376/) — **Supporting.** The guilt / moral-injury distinction used in the emotional-forensics layer (preliminary model, no consensus definition).
18. Brady, W. J., Wills, J. A., Jost, J. T., Tucker, J. A., & Van Bavel, J. J. (2017). Emotion shapes the diffusion of moralized content in social networks. *Proceedings of the National Academy of Sciences*, 114(28), 7313–7318. DOI: [10.1073/pnas.1618923114](https://doi.org/10.1073/pnas.1618923114) — **Supporting.** Moral-emotional language spreads about 20% more per word — the basis for treating moral outrage as a distinct, measurable signal.
19. Quillivic, R., Auxéméry, Y., Gayraud, F., Dayan, J., & Mesmoudi, S. (2025). Linguistic markers for identifying post-traumatic stress disorder and associated symptoms: A systematic literature review. *Journal of the American Medical Informatics Association*, 32(8), 1350–1363. DOI: [10.1093/jamia/ocaf075](https://doi.org/10.1093/jamia/ocaf075) — **Supporting.** 58 studies on PTSD linguistic markers, pooled AUC 0.81, only 8 at low risk of bias — the caution that text-based detection is far weaker than its headlines suggest. (An earlier draft gave this paper the wrong title; corrected after review.)
20. Dazzi, T., Gribble, R., Wessely, S., & Fear, N. T. (2014). Does asking about suicide and related behaviours induce suicidal ideation? *Psychological Medicine*, 44(16), 3361–3363. DOI: [10.1017/S0033291714001299](https://doi.org/10.1017/S0033291714001299) — **Supporting.** Asking directly about suicide does not put the idea in someone's head — the evidence behind the distress-response guidance.
21. Homan, S., et al. (2022). Linguistic features of suicidal thoughts and behaviors: A systematic review. DOI: [10.1016/j.cpr.2022.102161](https://doi.org/10.1016/j.cpr.2022.102161) — **Supporting.** 75 studies, 279,032 individuals: lexical, grammatical, and prosodic associations with suicidal thoughts and behaviors — and a reminder of how weak single-feature signals are.
22. Lao, C., et al. (2022). Analyzing suicide risk from linguistic features in social media. DOI: [10.2196/35563](https://doi.org/10.2196/35563) — **Supporting.** Linguistic features and machine-learning classification on social media posts, AUC roughly 0.66–0.68 — a useful warning that linguistic signals alone have limited individual-level accuracy.

### Related background

23. Carey, A. L., Brucks, M. S., Küfner, A. C. P., Holtzman, N. S., Deters, F. G., Back, M. D., Donnellan, M. B., Pennebaker, J. W., & Mehl, M. R. (2015). Narcissism and the use of personal pronouns revisited. *Journal of Personality and Social Psychology*, 109(3), e1–e15. DOI: [10.1037/pspp0000029](https://doi.org/10.1037/pspp0000029) — **Related background.** 4,811 people across five labs: narcissism is near-unrelated to first-person singular pronoun use — a caution against reading personality straight off pronouns.
24. Holtzman, N. S., Tackman, A. M., Carey, A. L., Brucks, M. S., Küfner, A. C. P., Deters, F. G., Back, M. D., Donnellan, M. B., Pennebaker, J. W., Sherman, R. A., & Mehl, M. R. (2019). Linguistic markers of grandiose narcissism: A LIWC analysis of 15 samples. *Journal of Language and Social Psychology*, 38(5–6), 773–786. DOI: [10.1177/0261927X19871084](https://doi.org/10.1177/0261927X19871084) — **Related background.** 15 samples, 4,941 texts: every linguistic correlate of narcissism was small (|r| < .10) — group-level patterns, not individual fingerprints.
25. Welch, J. E., et al. (2024). Tell me about yourself: Analyzing self-referential language use in borderline personality disorder. PubMed: [39536504](https://pubmed.ncbi.nlm.nih.gov/39536504/) — **Related background.** Self-referential language in BPD — and a null result worth remembering: no consistent between-group differences for self-reference, negative emotion, or physical words; only negative-tone words differed.
26. Felletár, F., et al. (2025). Increased self-focus and diminished informativity: Referential and structural properties of narrative speech production in borderline personality disorder. DOI: [10.1186/s40479-025-00324-0](https://doi.org/10.1186/s40479-025-00324-0) — **Related background.** Narrative speech in BPD, in native Hungarian speakers — a transfer caveat: pronoun patterns do not travel unchanged across languages.
27. Baker, J., & Beazley, P. I. (2022). Judging personality disorder: A systematic review of clinician attitudes and responses to borderline personality disorder. DOI: [10.1097/PRA.0000000000000642](https://doi.org/10.1097/PRA.0000000000000642) — **Related background.** 37 papers on how clinicians respond to BPD — the observer/institutional bias side of the framework.
28. Hill, E., Wells, R., & Chen, W. (2025). Narrative and non-narrative discourse skills in ADHD across the lifespan: A systematic review of the literature. *Journal of Attention Disorders*, 2026, 30(5), 629–648 (published online 18 November 2025). DOI: [10.1177/10870547251389329](https://doi.org/10.1177/10870547251389329) — **Related background.** 39 studies on ADHD discourse — narrative structure as a population-level pattern, not a diagnostic test.
29. de Marchena, A., et al. (2025). Communication in autistic adults: An action-focused review. *Current Psychiatry Reports*, 27(8), 471–481. DOI: [10.1007/s11920-025-01616-6](https://doi.org/10.1007/s11920-025-01616-6) — **Related background.** Communication in autistic adults — the double-empathy context for reading neurodivergent language without pathologizing it.
30. Tufts, B., Zhao, X., & Li, L. (2025). A practical examination of AI-generated text detectors for large language models. *Findings of NAACL 2025*, 4839–4856. [ACL Anthology](https://aclanthology.org/2025.findings-naacl.271.pdf) — **Related background.** Detector performance collapses on unfamiliar models and conditions (TPR@.01 as low as 0%) — the warning that applies to every automated text judgment in this project, including its own.
