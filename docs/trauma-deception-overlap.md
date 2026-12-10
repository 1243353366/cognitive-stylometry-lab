# Trauma / deception linguistic overlap — both sides

Why the tool shows competing explanations for the same pattern, and
where probability is allowed to appear.

## The line

- **Show both sides** means: for each observed pattern
  (fragmentation, repetition, agency blur, source-attribution
  uncertainty, certainty markers), list the competing explanations
  that can produce it — trauma-consistent, strategic/deception-
  consistent, and ordinary causes (exhaustion, stress, medium,
  translation, baseline style, interview conditions) — with what
  external context would discriminate. No ranking into a verdict.
- **Probability attaches only to calibrated pattern attribution**
  (calibration pass 1 on synthetic samples: source attribution
  accuracy 0.822, every miss fell to "unknown", zero false claims),
  labelled as such. **Never** a probability that a person is lying,
  and never a probability of trauma, PTSD, or any diagnosis.
- No credibility score under any name. **Not a diagnosis.**

The output lives in `both_sides` alongside the seven sections and
the said/known/inferred/unknown summary, and travels in the export
with the same labelling.

## Verified from source

- **Herlihy, Scragg & Turner (2002), BMJ 324:324–327.**
  Discrepancies between repeated accounts are common; participants
  with high PTSD symptom levels showed more discrepancies as time
  between interviews increased; peripheral details changed more
  than central ones. Inconsistency does not imply fabrication.
- **Rogers, Fox & Herlihy (2015), Psychology, Crime & Law 21:139–155**
  (Royal Holloway). An actor performed four versions of a fictional
  asylum interview varying predefined "trauma" and "deception"
  behaviours; 118 students rated credibility. The version with
  both trauma and deception behaviours was rated significantly
  less credible than trauma behaviours alone, with content held
  constant. Note the correction to a common retelling: the study
  does not show a "pure trauma" account rated deceptive; it shows
  combined cues punished, and behaviour — not content — driving
  ratings.
- **Zoellner, Foa, Brigidi & Przeworski (2000), Journal of
  Abnormal Psychology 109:517–524.** Deese–Roediger–McDermott word
  lists: trauma-exposed women, with and without PTSD, falsely
  recalled more unpresented critical words than non-exposed
  controls; false recall related to symptom severity. Laboratory
  materials only; the authors caution against reading this as
  false memories of traumatic events. Source-monitoring error in a
  word-list task is not evidence about any real account.
- **Newman, Pennebaker, Berry & Richards (2003), Personality and
  Social Psychology Bulletin 29:665–675.** Five samples, LIWC:
  classification of true/false stories 67% with topic constant,
  61% overall. Liars used fewer self-references, more negative
  emotion words, lower cognitive complexity. Group-level,
  modest accuracy, laboratory stories — not a per-person test.
- **Hauch, Blandón-Gitlin, Masip & Sporer (2015), meta-analysis
  of 79 linguistic cues across 44 studies.** Small effects,
  heavily context-dependent: deceivers produced more motion verbs,
  more negation and negative-emotion words, fewer exclusive and
  tentative words, fewer first-person pronouns overall but more
  second/third-person. Pronoun effects are contradictory and
  moderator-dependent across studies. Honest summary: small,
  direction-dependent effects, not stable enough for
  individual-level inference.
- **Picornell (2013), Linguistic Evidence in Security, Law and
  Intelligence 1(1); Aston PhD thesis 2012; Cambridge University
  Press Element, The Linguistics of Analysing Deception in Written
  Texts.** Single-corpus, small sample: verb strings, cognition
  words, and shifted self-reference (including "me") clustering in
  deceptive episodes has been *reported* there. Bucket: "this
  pattern has been reported," not "this is how liars talk."  Written witness
  statements analysed as episodes: cue interaction/progression
  predicted deceptive statements better than whole-statement cue
  counts in her sample; ambiguity-associated word classes
  (negation, cognition words, verb strings, vague pronouns)
  clustered in a "prolix and personal" deceptive strategy. Thesis-
  scale, high-stakes statements, one research programme — treat
  effect sizes as provisional.
- **Auxéméry (2019) and Auxéméry & Gayraud (2020), L'Évolution
  Psychiatrique — SPLIT.** Exploratory qualitative work with French
  soldiers with PTSD proposing a psycho-linguistic traumatic
  syndrome: traumatic anomia, linguistic repetition, discursive
  disorganisation. Proposed/exploratory, not established
  diagnostic criteria.
- **Agency in domestic-violence narratives, L'Encéphale 2023;
  49(5):516–524.** 19 women with PTSD after domestic violence plus
  matched controls, SPLIT-10 coding: traumatic narratives contained
  more first-person singular and direct-object pronouns and more
  passive-voice verbs than non-traumatic narratives. Small sample,
  French, exploratory scale.
- **Gunraj et al. (2016), Computers in Human Behavior 55:
  1067–1075.** 126 undergraduates: one-word text replies ending in
  a period were rated less sincere than the same replies without;
  no such difference for handwritten notes. Perceived sincerity of
  punctuation, not deception detection.
- **Korean paralinguistic deception study, Journal of the Korea
  Contents Association.** 92 college students, mock-theft
  interrogation: speech speed and fillers differed for closed
  critical questions; response latency, length, and fillers for
  open ones. Question-type dependent, laboratory stakes, speech —
  not text.

## Excluded as unverified

Claims circulating in secondary summaries that could not be
verified from the source itself are not used here. The specific
"me used twice as much in deceptive episodes" figure is reported
only as a single-corpus pattern above, without the multiplier.
No citation without a checked source.

## What this means for the tool

The same surface pattern — fragmentation, repetition, pronoun and
agency shifts, source blur, certainty change — appears in
trauma-consistent accounts, in strategic accounts, and in ordinary
tired, hurried, translated, or second-language writing. That
overlap is exactly why the tool lists explanations side by side
and asks what context would discriminate, instead of scoring the
person. Probability stays where calibration put it: on how often
the pattern label itself was right in synthetic tests.

## Retelling mechanics: how certainty grows without evidence

Companion mechanics for the narrative-change and hearsay patterns.
Extends [evidence-and-silence.md](evidence-and-silence.md) and the
allegation-genealogy material in
[allegation-specificity.md](allegation-specificity.md); it does not
replace them.

- **Allport & Postman (1945, Transactions of the New York Academy
  of Sciences; The Psychology of Rumor, 1947).** Serial retelling
  of a pictured scene, person to person: about 70% of details were
  lost within five to six transmissions. Three processes describe
  the drift. *Leveling*: condensation — qualifiers and peripheral
  detail are shed first (interpretation: hedges are the least
  tellable part of an account). *Sharpening*: the surviving details are
  selected and emphasised, usually the ones confirming the
  teller's expectations or interests. *Assimilation*: what remains
  is reshaped toward the teller's attitudes and stereotypes —
  described as it ought to be, not as it was. Caveat carried from
  the literature: this is serial retelling, not eyewitness
  perception, and later retellings of the famous razor result
  enlarged it (Treadway & McCloskey, 1987). It shows what chains
  do to accounts, not what any one teller did.
- **DiFonzo & Bordia (2007, Diogenes 54:19–35; Rumor Psychology,
  2007).** Rumor as collective sense-making: unverified,
  instrumentally relevant statements arising in ambiguity or
  threat, transmitted from fact-finding, relationship-enhancement,
  and self-enhancement motives. Content stabilises around whatever
  explanation resolves the ambiguity for the group — plausible
  causal completeness can outcompete accuracy in what survives.
  (An "innovation + preservation" pairing attributed to this work
  in secondary summaries could not be verified from source and is
  not used here.)
- **Mechanism link.** Underneath retelling drift sits
  source-monitoring failure: as a claim passes between tellers,
  its origin tag ("someone told me", "I think") is exactly the
  qualifier leveling sheds. Certainty then inflates because the
  source was lost, not because evidence improved — a secondhand
  report arrives sounding witnessed. That is why this tool treats
  rising certainty across versions as a pattern to explain from
  several sides, and asks for the earliest version and the source
  of each detail, rather than reading confidence as corroboration.

## Confidence and role: two verified context effects

- **Rees, Tsai, Kopelman & Hu (2024), Negotiation and Conflict
  Management Research 17:153–181.** Field study plus two
  experiments in disagreement settings: expressed confidence
  signals competence and persuades when felt competitiveness is
  low (inferred from the neutralisation result below); under high felt
  competitiveness the competence signal is neutralised and
  confidence reads as dominance instead, with dominance itself an
  inconsistent predictor of persuasiveness. The same confident
  wording is read differently depending on whether the reader
  feels in opposition — a reader-side effect, not a property of
  the writer's honesty.
- **Gillespie & Cornish (2010), Papers on Social Representations
  19:5.1–5.13 (LSE).** In the Director/Follower map task, the
  assigned role position — as participants construe it through
  status-laden representations of directing and following —
  produced the behaviour: Directors spoke
  more, issued more commands, asked fewer questions, ignored more
  utterances, and were ignored less. Communicative dominance can
  be a role position people are placed in, not a trait — relevant
  whenever command-heavy or question-light wording is read as
  evidence about a person rather than about their position in the
  exchange.

Thomas-Kilmann modes and the engagement/seeking/escalation
distinction live in [conflict-spectrum.md](conflict-spectrum.md)
and are not duplicated here.
