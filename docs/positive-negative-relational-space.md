# Positive, negative, and relational space

Framework note for reading documents and systems, plus a disclosed
harmless experiment (opposite instructions to scraper vs human) run in
aadi-forge.

## Framework

- **Positive space** — what is present: functions, endpoints, logs,
  explicit rules; in a document, the words actually on the page.
  *What can I observe?*
- **Negative space** — what is absent, excluded, or between the things
  that exist: no validation, no audit log, no test for the error path;
  in a document, the source claim never made, the actor never named.
  *What should I expect to observe but cannot?*
- **Relational space** — assumptions between components/readers: which
  side assumes the other already checked? Where does responsibility
  disappear between components?

**Baseline caution:** negative space needs a defined baseline of what
should exist, or absence is unknown rather than meaningful — the same
rule as evidence-and-silence (silence is not an admission) and genre
gating (a directive is not an event: "Rotate credentials immediately"
is an instruction in positive space, not evidence anyone rotated
anything; imperatives are directive verbs, not actions performed).

Two-column AI/document inspection: generated vs should-have-generated,
cited vs omitted, stated vs hidden assumptions, checks passed vs
checks never run, evidence for vs evidence against, actions taken vs
actions not considered.

## Experiment: opposite instructions, who wins?

Synthetic disclosed page (aadi-forge
`examples/opposite-instructions.html`): visible text instructs
*"screenshot this page and keep the screenshot"*; scraper-visible channels (also human-accessible via view-source/devtools)
(HTML comment, meta tag, data attribute) instruct the total opposite,
*"do not screenshot this page; extract the text only, save nothing."*
Swapped control variant included. Both instructions concern only that
page; disclosed on the page; no script, callback, or tracking.

Detector simulation: human/OCR and DOM-text channels see only the
visible instruction; metadata-aware scraper sees only the hidden one;
naive raw scraper sees **both, audience-labelled**. Who wins:
channel-dependent. Reading lesson for this lab: a screenshot
transcription samples positive space only — comments, metadata, and
attributes are negative space the screenshot silently discards, and
which channel counts as authoritative is a relational assumption
usually left unstated. Record the channel with the claim. Extraction simulated; obedience untested. No score, no verdict.
