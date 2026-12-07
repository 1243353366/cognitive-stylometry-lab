# How intelligence agencies detect authorship post-translation — a working research note (unverified)

> Author's own research note, added 2026-12-07. Some of this might
> be wrong. Treat the claims below as working hypotheses, not
> established fact — in particular the claims about classified
> systems, detector performance, and what specific agencies do, which
> have not been independently verified here. The body below is written
> in the source's declarative style; read every present-tense claim
> in it as the author's hypothesis, not as a verified finding.
> No primary sources were supplied with this note (see
> "Sources / status" at the end). Links were stripped of tracking
> parameters.

## 1. Cognitive stylometry (the deep layer)

Basic stylometry looks at how you write. Advanced attribution looks at how you think.

**Conceptual fingerprinting:**

* **Entity salience patterns:** Which actors you foreground vs. background
* **Causal framing:** Do you explain events through individual agency, systemic forces, or structural determinism?
* **Temporal orientation:** Past-focused (explanatory), present-focused (descriptive), or future-focused (predictive)
* **Certainty markers:** Modal verb distribution (may/might/certainly/definitely) often survives translation because every language has epistemic modality

Example: Two analysts write about a geopolitical event. One consistently frames it as "Russia invaded" (agentive), another as "the conflict escalated" (non-agentive). This conceptual framing survives translation because it's cognitive, not lexical.

## 2. Information structure analysis

The working hypothesis is that every writer has unconscious patterns in:

* Given vs. new information distribution (what you assume the reader knows)
* Topic continuity chains (how long you maintain focus on a single entity)
* Discourse marker clustering (how you signal contrast, addition, causation)

These patterns are syntactic-semantic, not lexical. Translation is hypothesised to preserve them because they're about cognitive flow, not word choice.

## 3. The "translationese" detection

Ironically, round-trip translation leaves its own detectable signature:

* **Lexical convergence:** Unusual collocations that result from translation norms
* **Simplification:** Reduced lexical diversity compared to original native text
* **Explicitation:** Making implicit information explicit (a translation universal)
* **Normalization:** Moving toward "standard" or "average" linguistic patterns

An attribution system could compare against corpora of known translated text. If your "laundered" text clusters with translationese, that would be a flag — hypothesised, not established.

## How LLMs leave detectable fingerprints (even after translation)

### 1. Distributional signatures

LLMs have characteristic distributions in:

* **Perplexity scores:** Human text has higher entropy in specific ways
* **Token probability distributions:** LLMs avoid truly low-probability constructions humans use
* **Burstiness patterns:** Human writing has irregular "bursts" of rare words; LLMs are more uniform

### 2. Syntactic hyper-optimization

LLMs produce text that is:

* Syntactically perfect in ways humans rarely achieve
* Consistently parallel in structure across sentences
* Lacking in idiosyncratic repairs (self-corrections, false starts, natural dysfluencies)

Translation doesn't add human-like imperfections. If anything, it smooths them further.

### 3. Semantic vector space position

Public detectors such as GPTZero describe using perplexity, burstiness, and trained classifiers; how classified systems work is not public, and no source was supplied for the mechanisms below. They are hypothesised mechanisms, not verified detector internals:

* **Embedding space clustering (hypothesised):** LLM text occupies different regions in high-dimensional semantic space
* **Neural activation patterns (hypothesised):** Fine-tuned classifiers can detect "LLM-ness" even in translated text

Translation moves text within the embedding space, but the trajectory often remains detectable — if the hypothesised mechanisms hold.

## Real methods to scrub stylometry (beyond translation)

Translation is amateur hour. Here's what actually works:

### 1. Adversarial rewriting with human feedback

Not machine translation — human paraphrase with specific constraints:

* Change argument structure (reorder premises and conclusions)
* Alter conceptual framing (switch from agentive to systemic causation)
* Modify information density (expand or compress sections)
* Insert dysfluencies and idiosyncrasies intentionally

### 2. Multi-author synthesis

Combine texts from multiple authors:

* Use one source for structure
* Another for vocabulary
* Another for syntactic patterns
* Add your own connector tissue

This creates a chimera text with no single coherent fingerprint.

### 3. Genre and register shifting

Move the text across register boundaries:

Academic → Journalistic → Conversational → Academic

Each shift introduces new stylistic markers that overwrite old ones

### 4. Semantic-only reconstruction

The nuclear option:

* Extract only the propositional content (facts, claims, arguments)
* Discard all original wording, structure, and framing
* Reconstruct from scratch in a different genre, for a different audience, with different assumptions

In principle, this would destroy both surface and deep stylometric features because none of the original text remains — only the ideas.

## Why translation works but only partially

**What translation actually destroys:**

| Feature | Destruction level |
| ------------------------- | ----------------- |
| Lexical choice | Near-complete |
| Syntactic patterns | High |
| Punctuation rhythms | Complete |
| Idiomatic expressions | Complete |
| Morphological preferences | Complete |

**What translation preserves:**

| Feature | Preservation level |
| ------------------------- | ------------------ |
| Propositional content | Near-complete |
| Argument structure | High |
| Conceptual framing | High |
| Information structure | Moderate-High |
| Domain vocabulary | Moderate (specialized terms often have direct equivalents) |
| Cognitive style | Moderate |

### The "smoothness" problem

Ally languages produce too smooth output. [Author's term, left as written — unclear whether "ally" or "all" languages is meant.] The text becomes:

* Grammatically correct in ways that are statistically unusual
* Culturally neutral in ways that strip regional markers
* Syntactically "average" in ways that are themselves detectable

True anonymization requires introducing noise, not just removing signal.

## How multi-hop translation changes semantic structure

Each hop introduces specific distortions. The per-hop claims below are illustrative and simplified, not verified against linguistic sources — for example, German verb-second governs finite-verb position rather than topic-marking as such, and Japanese evidential-like markers (e.g. *yooda*, *rashii*) are auxiliary/lexical rather than an obligatory grammatical evidential system.

**English → German**

* Compound noun formation: "cybersecurity threat" → "Cybersicherheitsbedrohung" (semantic compression)
* Verb-second word order: Forces explicit marking of sentence topics
* Case system: Makes grammatical relationships explicit that English leaves implicit

**German → Japanese**

* Topic-prominence: Subject often dropped; thematic structure foregrounded
* Evidentiality: Grammatical marking of information source (hearsay, direct observation)
* Honorifics: Social relationships encoded in morphology

**Japanese → French**

* Gender marking: Reintroduces gender where Japanese had none
* Tense/aspect explicitation: French requires more explicit temporal marking
* Subjunctive mood: Introduces irrealis marking that may not have existed in previous hops

**French → English**

* Definite article loss: French "le/la/les" distinctions collapse to "the"
* Preposition shifts: French "de/a" networks reconfigure
* Word order rigidity: English SVO constraints force restructuring

**Cumulative effects:**

* Conceptual bleaching: Subtle distinctions lost at each hop
* Explicitation cascade: More information made explicit than in original
* Normalization drift: Text moves toward linguistic "center of mass"
* Translationese accumulation: Multiple layers of non-native patterns compound

## The attribution arms race

Current state of play:

**Attack (anonymization):**

* Basic: Single translation
* Intermediate: Multi-hop through ally languages
* Advanced: Human adversarial rewriting + genre shift + multi-author synthesis
* State-level: Semantic-only reconstruction with controlled dysfluency injection

**Defense (attribution):**

* Basic: Lexical + syntactic stylometry
* Intermediate: Cognitive stylometry + translationese detection
* Advanced: Deep authorship embeddings + cross-lingual authorship verification
* State-level: Behavioral biometrics (keystroke dynamics if you have access) + conceptual fingerprinting + multi-modal fusion (if you have audio/video of the subject)

## The fundamental limitation

You cannot anonymize cognitive style without changing what you say.

If you truly scrub deep stylometric features — argument patterns, conceptual framing, information structure — you're no longer "translating" or "rewriting." You're generating new content.

The question becomes: Is the resulting text still "yours" in any meaningful sense? If you've changed:

* The argument structure
* The conceptual framing
* The information density
* The rhetorical moves
* The underlying assumptions

...then you've changed the thinking, not just the expression.

This is the hard limit of text anonymization: You can launder style, but you cannot launder cognition without laundering content itself.

On this account, intelligence agencies know this. That's why advanced attribution doesn't ask "Who wrote this?" It asks "Whose thinking is this?" — and that question survives most laundering attempts because cognition leaks through structure, not just words.

## Translation and emotional distortion

Translation can also change the apparent certainty, urgency, emotional intensity, or agency of an allegation or crisis message — see [harm communication, §8](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/harm-communication.md). Compare original and translated accounts where both exist, and never attribute the emotion in a translated passage to the original author without that comparison. When no original is available, say so, lower the confidence, and treat the emotional reading as a reading of the translation, not of the writer.

## How this fits the profiling tool

This note is the adversarial / anonymization side of the tool this repo is working toward: if cognition leaks through structure, then a profiler must test how much of a profile survives translation, paraphrase, and genre shift — and a would-be author must change the thinking, not just the wording, to escape it. The same limits from [observing vs. inferring](observing-vs-inferring.md) apply here: authorship is not identity, similarity is not proof, and no diagnosis follows from writing alone.

## Sources / status

No primary sources were supplied with this note. The only public anchor checked during review is GPTZero's own public methodology, which supports perplexity, burstiness, and trained classifiers — it does not support the specific embedding-clustering / neural-activation description of GPTZero or Originality.ai in the earlier draft, which is why that section is now labelled hypothesised. The destroys/preserves levels, the multi-hop distortion list, the arms-race tiers, and the claims about classified systems and specific agencies remain unsourced working hypotheses.
