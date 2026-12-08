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

I'm curious about how people think. The words people choose — their
lexicon — and the verbs they use say a lot about the person, and
about the feeling they feel.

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
