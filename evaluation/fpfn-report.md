# Per-layer FP/FN — cognitive-stylometry-lab (task piece C)

Repo untouched (git status clean; HEAD 230b0d4). Artifacts: datasets.py
(hand labels), evaluate.py, results.json (full errors), this report.
Baseline suites pass: screenshot 93, corpus 41, bridge 24, calibration 4.

## Methods / codebook / circularity

Existing: genre-dataset 64, calibration dataset 60 segments (agency/modality
exhaustively relabelled by me — shipped labels are `*_contains`, recall-only,
so precision was previously unmeasurable). Synthetic additions in /tmp only:
60 source/agency/modality segments (15/source class), 30 pronoun/verb-count
segments, 52 directive/heading lines, 32 genre docs (24 single-genre
~50w + 8 mixed). Labels by semantic definition: source = how information is
presented (hedged assertion = inference; quoted firsthand = hearsay outer;
hypothetical/question = unknown); agency actor = explicit agent/subject
(incl. named, passive by-agent, inanimate), recipient = person
affected/receiving/patient, experiencer = first-person perceiver/thinker/
witness actually claimed; modality semantic exhaustive; pronoun/verb counts
= occurrences in context, any inflection, noun homographs excluded, verb
field by meaning (entered/left = physical+movement, per doc); genre by
communicative purpose; directive measured twice (imperative mood vs
directive function incl. deontic). Count TP/FP/FN occurrence-level
(TP=min(pred,truth) per segment-class).
LIMITS: I read the implementation before labelling, so this is not blind;
hard negatives target semantics but selection bias is real and rates will
not transfer. Synthetic docs <200w (genre layer has no minimum; explain
run with enforce_minimum=False). Single labeller, no inter-rater check.
Some labels debatable (actor for inanimate subjects; must-have = certain;
one-of-them impersonal) — errors list in results.json lets reader rescore.

## 1. Layer 0 genre

Existing 64: acc 0.469, macro-F1 0.418; family 0.641, macro-F1 0.552.
Per class TP/FP/FN/TN, P/R: narrative 4/15/4/41 .211/.500; testimony
2/2/6/54 .500/.250; policy 6/7/2/49 .462/.750; procedure 6/8/2/48
.429/.750; instruction 6/1/2/55 .857/.750; argument 0/0/8/56 -/0;
research 0/0/8/56 -/0; reflection 6/1/2/55 .857/.750. Narrative is the
sink (FP15). Family: account 12/11/4/37 .522/.750; directive 23/11/1/29
.676/.958; exposition 0/0/16/48; reflection 6/1/2/55.
Confidence strata: low 10/28 (0.357), moderate 20/36 (0.556), high 0 docs.
Length alone does nothing: repeating each sample to >=200w acc still 0.469
(shares invariant); joining all 8 same-genre samples (~230-290w):
narrative/policy/procedure/instruction/reflection correct, testimony->
narrative, argument->policy, research->narrative. So "short samples"
excuse in genre-calibration.md is only partly true — feature set, not
length, is the binding constraint for exposition/testimony.
Synthetic 24 single: acc 0.625, macro-F1 0.562; family 0.708.
narrative 1/2/2, testimony 1/0/2, policy 3/2/0, procedure 3/3/0,
instruction 3/0/0, argument 0/0/3, research 1/0/2, reflection 3/2/0
(TP/FP/FN). Confidence low 2/7, moderate 13/17. Errors: third-person
narrative -> procedure x2 (no past_first_person, sequence feature feeds
procedure); argument -> policy x2 (deontic+abstract surface = policy),
-> reflection; research -> procedure/reflection; testimony -> narrative x2
(margin .18-.20, moderate confidence).
Mixed: cross-family mixed flagged 3/6 (single-paragraph mix missed —
blocks need blank lines; research block read policy; narrative block read
procedure). Same-family mixes correctly unflagged by design. No single
doc falsely flagged mixed (0/24).

## 2. Directive gating (the consequential layer)

Gate suppression (truth directive-family vs gates suppressed):
existing TP23 FP11 FN1 TN29, P.676 R.958 spec.725. NOTE docs count only
account->directive (4) as wrongly suppressed; exposition->directive (7)
also suppresses source/agency/stylometry — true FP is 11/40 non-directive.
Synthetic 32 (incl. mixed): TP10 FP7 FN0 TN15, P.588 R1.0 spec.682.
FPs: 2 narrative, 2 argument, 1 research, 2 mixed. Stylometry
not_assessed mirrors gate exactly (same numbers). Gate ignores
confidence: existing 12 suppressions at low confidence (6 of them FP);
synthetic 5 low-conf suppressions (3 FP: narr-1, narr-3, res-1, all
procedure 0.20-0.29). Fail-open design intent is inverted in practice:
recall .96-1.0, precision .59-.68 — it over-suppresses.
Per-segment directive_verb, 52 lines: imperative mood TP8 FP5 FN12 TN27
P.615 R.400; directive function TP8 FP5 FN20 TN19 P.615 R.286 (all 8
deontic directives missed: "You must rotate keys", "Staff must wear
badges", "No smoking"). FN imperatives are ordinary verbs outside the
security list: stir/preheat/click/sign/read/call/turn/add/wait/bring,
"Please send", curly "Don’t touch" (tokeniser splits don/t).
FP: prefix path returns any next token — "Never have I seen"->have,
"Always ready, she waited"->ready; adjective/noun heads "Open doors
let in the cold"->open, "Close friends gathered"->close, "Check: the
locks were secure"->check.
Heading: TP6 FP4 FN2 TN40 P.600 R.750. FP title-case sentences
("Maria Walked Home", "The Committee Approved The Budget", "Rotate
Credentials Now" — also a true imperative, so segment excluded from
prose/stylometry as heading+directive), FN lowercase heading, "Scope:".
Stored-genre trust: hand-supplied document_genre=policy on account text
suppresses everything incl. stylometry; explain never re-checks stored
genre against text (caller-supplied suppression).

## 3. Source attribution

Existing 60: acc .650 macro-F1 .608; firsthand 5/0/5/50 R.500, hearsay
7/0/7/46 R.500, inference 3/0/9/48 R.250, unknown 24/21/0/15 P.533.
Claimed-vs-unknown TP15 FP0 FN21 TN24 P1.0 R.417.
Synthetic 60 (harder, balanced): acc .400 macro-F1 .373; firsthand
4/2/11/43 P.667 R.267, hearsay 3/0/12/45 R.200, inference 3/0/12/45
R.200, unknown 14/34/1/11 P.292. Claimed TP11 FP1 FN34 TN14 P.917 R.244.
"Zero false claims" does not survive hard negatives: FP firsthand on
quoted '"I saw him leave," she said' and hypothetical "If I saw him
tomorrow, I would tell you". Everything else falls to unknown: watched/
observed/present/remember/looked/negated-see firsthand; according-to/
mentioned/word-is/people-saying/claimed/stated/reported/whispered
hearsay; seems/must-have/probably/perhaps/obviously/might/suggests/
clearly/undoubtedly inference. Pattern set is 3 regexes; coverage is
the whole story.
Dataset label inconsistency (existing): modality-only inference labelled
unknown for probably (seg-18), maybe (34), might (36), obviously (32)
but inference for perhaps (35), might (56), probably (50), obviously
(58). Same marker, both labels — pass-2 relabel was partial; 0.650 is
partly label noise in both directions.

## 4. Agency / modality (precision now measured)

Existing exhaustive relabel 60: agency exact-set 31/60; actor TP27 FP1
FN20 TN12 P.964 R.574; recipient 14/2/1/43 P.875 R.933; experiencer
7/1/7/45 P.875 R.500; micro P.923 R.632 F1.750. (Shipped recall .776
over contains-labels; exhaustive recall lower, precision high.)
Synthetic 60: exact 21/60; actor 27/0/23/10 P1.0 R.540; recipient
10/4/0/46 P.714 R1.0; experiencer 6/3/14/37 P.667 R.300; micro P.860
R.537. Actor = segment-initial pronoun only: named actors (Maria,
neighbour, someone, announcement, rain) all FN -> agency_blur FP
downstream. Recipient FP: possessive her ("I noticed her hands"),
"in front of me", "behind them", "under us". Experiencer FP: quoted I,
hypothetical I-saw, "I heard that" (hearsay receiver counted
experiencer); FN watched/observed/present/remember/suspect/assumed
(assumed missing from experiencer regex though in source pattern).
Patient-as-actor FP: "She was pushed against the wall" -> actor.
Modality existing: exact 54/60, micro TP15 FP0 FN7 P1.0 R.682
(certain R.429, possible/intended R.750, hypothetical R1.0).
Synthetic: exact 49/60, micro TP9 FP5 FN8 P.643 R.529; certain 2/0/3,
possible 3/2/4, intended 2/1/1, hypothetical 2/2/0.
DEFECT: _modality substring match (m in lower), no word boundaries:
"Life is different"->hypothetical (if), "mighty"->possible (might),
"unplanned"->intended (planned); ability could->possible. These become
both_sides possibility pattern + writing-profile "hedged" strength.

## 5. Pronoun / action-verb observed counts (30 segments)

Pronouns: exact 26/30, micro TP68 FP1 FN3 P.986 R.958; fps/fpp/sp
perfect, tp 32/0/1, impersonal 8/1/2. Errors: one's, it'll, he'll
missing; numeral "one day" FP. Strongest layer — shares trustworthy:
aggregate fps share obs .1739 vs hand .1690, tp .4638 vs .4648.
Verb semantics: exact 15/30, micro TP31 FP4 FN30 P.886 R.508, MAE 1.13
counts/segment. Per class R: phys .438, comm .100 (1/10!), mental .429,
caus .667, move .545, intent 1.0, perc .800, epist 1.0. Past-tense-only
tiny lists: present/base/gerund forms all FN (strikes/tells/thinks,
say/mention/repeat/threaten, running/shouting/chasing, grab/force/
prevent, touch/take, follow, arrived). FP noun homographs: "The saw
cut her felt hat on the left side" -> perception x2 + movement.
DEFECT: bare "heard" counted perception AND epistemic (in both lists;
disambiguation only removes perception for heard-that) — doc says bare
heard = perception. Every bare heard inflates epistemic count.
Abstraction: exact 16/30, micro TP26 FP2 FN28 P.929 R.481; desc R.400,
interp R.421, state R.667. Aggregate obs desc8/interp8/state12 vs hand
20/19/15 — action counts understate by >half, state share inflated;
any desc:state ratio reading is artefactual.
Derived: third_person_action_segments obs 5 vs hand 11; experiencer
segments obs 2 vs hand 3 (1 FP heard-that, FN suspect + "I myself saw").
Tense: exact 15/30 micro P.923 R.462; past R.389 (7-word past list),
future R.600 (’ll missed), ongoing P.667 R.667 ("going to" also ongoing
FP; had-been-waiting FN).
POS VERB tokens: TP26 FP2 FN57 P.929 R.313 — only list verbs tagged.

## 6. Both-sides / writing profile probes

Named-actor account (Maria/Daniel/Sarah, every actor named): agency
blurred 4/5 both_sides, profile "Agency blurred or absent in 5 of 5",
"No pattern strengths" — profile weakness is parser artefact, presented
as writing weakness (both-sides caveat exists but headline is wrong).
Complete 5-word sentences x4: fragmentation 4/4. Normal repetition
("the committee said the committee would..."): repetition 1 and genre
procedure -> whole doc suppressed/not_assessed. Substring-modality doc:
possibility pattern + hedged strength from "mighty". Directive doc
clean: directive pattern 20, no blur/source-uncertainty, not_assessed.
Fragmentation (<=5w) and repetition (any repeated >=4-letter word)
definitions guarantee FP on ordinary prose; no FP rate was previously
reported for any both_sides pattern.

## 7. Bridge/profile (no classifier; logic conformance)

11/12 spec cases pass (convergence, conflict->uncertain, frequency
never raises, same-layer no convergence, opposes/unclear handling).
Fail: 2 possible supporting layers + 1 low unclear obs -> low, because
all-obs-must-be-possible includes unclear/opposing obs; arguably
defensible, but undocumented and inconsistent with "unclear is neither".
Validation raises correctly x5; empty alternatives+context accepted
despite stacked-profile rules 1/6 requiring alternatives recorded.
Dimension matching is exact-string/case-sensitive (untested by suite).

## Fix suggestions (ordered by harm)

1. Gate on confidence: low-confidence directive -> applied (fail open as
   designed) or suppressed-with-flag; recount FP. Also report gate FP
   over all non-directive families, not account only.
2. Modality word boundaries (regex \b) — one-line, kills life/mighty/
   unplanned FP class. Same audit for other substring matches.
3. Source patterns: add quote/hypothetical/question guards before
   firsthand; expand hearsay (according to, mentioned, claimed, stated,
   reported, word is, people are saying, named-said) and inference
   (seems, must have, hedges, certainty adverbs) — or explicitly accept
   R~.25 and say so where 0.650 is quoted. Fix dataset label
   inconsistency (seg-18/32/34/36 vs 35/50/56/58) and rerun.
4. Agency: named/subject actor detection (even capitalised-name +
   verb heuristic), possessive-her recipient exclusion, experiencer
   verb list = source verb list, heard-that not experiencer, passive
   patient not actor.
5. Verb lists: add inflections (stemming or form lists) + common verbs
   per category, esp. communication; remove heard from epistemic list
   (keep heard-that rule); noun-homograph guard for saw/felt/left.
   Until then label action counts "list-matched verbs only, ~half of
   action verbs missed on hard synthetic" next to observed counts.
6. Directive verbs: expand list beyond security domain (or POS-lite:
   base-form verb + object), please-prefix, curly apostrophe
   normalisation in document_genre tokeniser, prefix path require
   candidate in verb list, deontic directive detection for gating.
7. Genre: exposition features (claim/support markers beyond abstract
   security nouns), third-person past-tense narrative feature,
   testimony reported-speech weighting; mixed detection within
   paragraph (sentence-window blocks).
8. Both-sides: fragmentation require fragment syntax not just <=5w;
   repetition require bigram/rare-word repeat; profile agency weakness
   wording must not assert blur when actor detection is pronoun-only.
9. Bridge: decide unclear-obs convergence semantics + test; require
   alternatives non-empty or drop rule claim.
10. Calibration runner: exhaustive agency/modality labels + precision,
    per-layer FP/FN table in docs; held-out synthetic set labelled by
    someone who has not read the lists (this set is not that).

Unverified: JS parity assumed from existing parity tests (not re-run
here beyond Python suites); real-world rates unknown by design.
