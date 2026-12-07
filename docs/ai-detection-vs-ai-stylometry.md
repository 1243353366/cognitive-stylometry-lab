# AI-generated text detection vs. AI linguistic fingerprint analysis

> Separate these into two things. Do not rely on a detector that
> gives a single percentage saying "this is AI." Examine both sides
> of the text, and the interaction between them. Decorative images
> from the source material were omitted; links were stripped of
> tracking parameters. The Pangram / Substack and NAACL claims below
> are as supplied and have not been independently verified here.

## 1. Separate the two things

Examine:

* The human author's syntax, vocabulary, discourse habits and reasoning patterns.
* The AI model's syntax, lexical preferences, phrase construction and structural habits.
* The interaction between them when a human edits, prompts, translates or rewrites AI output.

That last category is particularly important: a text can contain both human and machine contributions.

## 2. Use Pangram as your starting detector

**Pangram** — Substack's detector, integrated into Substack in July 2026.

[Pangram website](https://www.pangram.com/)

Substack's own documentation confirms its Scan for AI text feature uses Pangram to estimate human-written versus AI-assisted content. [Substack support: How can I detect AI on Substack?](https://support.substack.com/hc/en-us/articles/50891130623508-How-can-I-detect-AI-on-Substack)

Pangram's output is a percentage split, not a single yes/no: human, AI-assisted, **and AI-generated** fractions. That is exactly why a single percentage must not stand in for a linguistic profile — the baseline detector's output *is* percentages.

Use it as your baseline because it gives you a reference point against the platform you're studying.

## 3. Don't confuse detection with AI stylometry

Pangram's output is not a complete linguistic profile of the model.

For the second part of the project, add these dimensions:

| Feature family | What to examine |
| -------------- | -------------------------------------------------------------- |
| Lexical | Word frequency, vocabulary diversity, collocations |
| Syntactic | Clause structure, dependency patterns, sentence complexity |
| Morphological | Inflection, grammatical choices, part-of-speech distributions |
| Discourse | Transitions, paragraph organization, argument structure |
| Pragmatic | Hedging, certainty, politeness, disagreement and qualification |
| Punctuation | Commas, semicolons, parentheses, dashes, quotation habits |

Crucially, distinguish model identity from model-family tendencies. Similar models can share linguistic characteristics, and one model can produce substantially different styles under different instructions.

## 4. Build a research design

Layer A — Human authorship characteristics

* Stable linguistic patterns
* Individual variation over time
* Genre and audience effects
* Cross-language changes

Layer B — Machine contribution characteristics

* Model-generated lexical patterns
* Syntax distributions
* Discourse organization
* Human editing and machine contribution overlap

Layer C — Joint provenance

* Human-only samples
* AI-only samples
* Human-edited AI samples
* AI-edited human samples
* Translation and mixed-authorship samples

Note: the source calls this a two-layer design but lists three layers (A, B, and C) — C is the joint-provenance layer that holds the mixed cases together.

For this, use a controlled, consented corpus with known model and author provenance. You can analyze linguistic features with established NLP tooling such as spaCy and Stanza. They are feature-extraction tools, not authorship detectors.

## 5. One methodological warning

A 2025 NAACL study evaluated several AI detectors and found that performance could deteriorate substantially across unfamiliar models and conditions. [Tufts, Zhao & Li, *A Practical Examination of AI-Generated Text Detectors for Large Language Models*, Findings of NAACL 2025, pp. 4839–4856](https://aclanthology.org/2025.findings-naacl.271.pdf) — which reports true-positive rate at a 1% false-positive rate (TPR@.01) as low as 0% in some settings.

So don't treat agreement between detectors as proof. Measure false positives, false negatives, and performance on mixed-authorship text.

## 6. Recommendation

Pangram for the Substack-aligned detection baseline; linguistic feature extraction for the actual syntax and lexicon research.

## Sources

* [Substack support: How can I detect AI on Substack?](https://support.substack.com/hc/en-us/articles/50891130623508-How-can-I-detect-AI-on-Substack) — Scan for AI text, Pangram, July 21, 2026.
* [Tufts, Zhao & Li (2025), *A Practical Examination of AI-Generated Text Detectors for Large Language Models*, Findings of NAACL 2025](https://aclanthology.org/2025.findings-naacl.271.pdf) — detector performance on unseen models, TPR@.01 as low as 0%.
* [Pangram](https://www.pangram.com/)

## Both research questions

The distinction to preserve:

* **Question 1 — Model identity:** characterize which AI model produced a passage.
* **Question 2 — Model contribution:** characterize the linguistic contribution of AI regardless of which model produced it.

Those are different research questions. This project pursues **both** — without letting a detection percentage stand in for either.
