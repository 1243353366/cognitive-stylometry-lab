// Rule-based analysis engine for the Cloudflare Worker backend.
//
// JavaScript port of the Python engine (screenshot/ingest.py,
// screenshot/explain.py, corpus/scripts/annotate.py,
// corpus/scripts/normalize.py split_segments). Parity is enforced by
// golden tests (worker/test/parity.test.mjs) that run the same
// fixtures through Python and this module and require identical
// output. If you change one, change both.
//
// Honesty labelling, unchanged from Python: rule-based and
// template-driven, not a language model and not AI. No credibility
// score, no lie / danger / mental-illness / trustworthiness
// classification under any name. Inferred stays labelled inferred,
// unknown stays unknown, crisis material gets human support
// (988/911), not classification.

export const MIN_SAMPLE_WORDS = 200;
export const SAMPLE_TOO_SHORT_MESSAGE =
  'we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger.';

const PRINCIPLE =
  'Help people understand what was said, what is known, ' +
  'what is inferred, and what remains unknown.';

const LIMITS =
  "Limits: this explanation does not decide what is true, does not " +
  "diagnose anyone, and does not assign credibility. Items marked " +
  "'inferred' are readings of the wording, not findings about the " +
  'person who wrote it. Unknowns stay unknown until new evidence arrives.';

const GUARDRAIL =
  'What this will never do: it will never produce a credibility ' +
  'score, or classify someone as lying, dangerous, mentally ill, or ' +
  'trustworthy — or anything that functions as one of those under ' +
  'another name. Fragmented writing can be truthful and polished ' +
  'writing can be fabricating. Someone in crisis needs human support, ' +
  'not a linguistic classification. This tool improves the quality of ' +
  'human judgment; it does not replace it.';

const SUMMARY_METHOD =
  'Rule-based template summary (standard library only, not a ' +
  "language model and not AI): it restates the supplied record " +
  "and the annotator's low-confidence labels, sorted by what was " +
  'said, what is known, what is inferred, and what remains ' +
  'unknown. It adds no new knowledge.';

// Whitespace class matches Python str.split() exactly.
const WHITESPACE =
  // eslint-disable-next-line no-control-regex -- Python whitespace parity
  /[\t\n\v\f\r \u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/;

export function countWords(text) {
  return String(text || '')
    .split(WHITESPACE)
    .filter((token) => /[\p{L}\p{N}]/u.test(token)).length;
}

// Python repr() for a string, as used in explainer lines.
function pyRepr(value) {
  const text = String(value ?? '');
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  let out = quote;
  for (const char of text) {
    if (char === quote || char === '\\') out += '\\' + char;
    else if (char === '\n') out += '\\n';
    else if (char === '\r') out += '\\r';
    else if (char === '\t') out += '\\t';
    else out += char;
  }
  return out + quote;
}

const sortedSet = (values) => [...new Set(values)].sort();

// --- normalize.split_segments -------------------------------------

export function splitSegments(text) {
  const segments = [];
  for (const paragraphRaw of String(text).split('\n')) {
    const paragraph = paragraphRaw.trim();
    if (!paragraph) continue;
    for (const part of paragraph.split(/(?<=[.!?])\s+/)) {
      const trimmed = part.trim();
      if (trimmed) segments.push(trimmed);
    }
  }
  return segments;
}

// --- annotate ------------------------------------------------------

const VERB_CATEGORIES = {
  physical_action: ['grabbed', 'struck', 'followed', 'took', 'entered', 'left'],
  communication: ['said', 'texted', 'threatened', 'told', 'mentioned', 'repeated'],
  mental_state: ['believed', 'knew', 'suspected', 'thought', 'assumed', 'realized'],
  causation: ['caused', 'forced', 'prevented', 'allowed'],
  movement: ['entered', 'left', 'approached'],
  intentionality: ['planned', 'intended', 'attempted'],
  perception: ['saw', 'heard', 'noticed', 'felt'],
  epistemic: ['learned', 'discovered', 'heard'],
};

const MODALITY_MARKERS = {
  certain: ['definitely', 'certainly', 'clearly'],
  possible: ['probably', 'maybe', 'possibly', 'might', 'could'],
  intended: ['intended', 'planned', 'meant to', 'deliberately'],
  hypothetical: ['if', 'would', 'suppose'],
};

const FUNCTION_WORDS = new Set([
  'i', 'we', 'he', 'she', 'it', 'they', 'the', 'a', 'an', 'and', 'or',
  'but', 'of', 'to', 'in', 'on', 'at', 'that', 'this', 'is', 'was',
  'were', 'am', 'are', 'not', 'no', 'my', 'his', 'her', 'their',
]);

const SOURCE_PATTERNS = [
  [/\b(told me|heard that|someone (said|told))\b/i, 'hearsay claimed'],
  [/\b(I|we)\s+(thought|believed|suspected|assumed)\b/i, 'inference'],
  [/\b(I|we)\s+(saw|heard|noticed|felt)\b/i, 'firsthand claimed'],
];

const WORD = /[A-Za-z']+/g;

function verbCategories(word, segment) {
  const lower = word.toLowerCase();
  const cats = new Set();
  for (const [category, words] of Object.entries(VERB_CATEGORIES)) {
    if (words.includes(lower)) cats.add(category);
  }
  if (lower === 'heard' && /\bheard that\b/i.test(segment)) {
    cats.delete('perception');
    cats.add('epistemic');
  }
  return [...cats].sort();
}

function modality(segment) {
  const lower = segment.toLowerCase();
  const found = new Set();
  for (const [label, markers] of Object.entries(MODALITY_MARKERS)) {
    if (markers.some((marker) => lower.includes(marker))) found.add(label);
  }
  return [...found].sort();
}

function sourceAttribution(segment) {
  for (const [pattern, label] of SOURCE_PATTERNS) {
    if (pattern.test(segment)) return label;
  }
  return 'unknown';
}

function tenseAspect(segment) {
  const lower = segment.toLowerCase();
  const labels = new Set();
  if (/\b(was|were|had|took|entered|left|said|threatened)\b/.test(lower)) {
    labels.add('past');
  }
  if (/\b(will|going to)\b/.test(lower)) labels.add('future');
  if (/\b(is|am|are|was|were)\b.*\b\w+ing\b/.test(lower)) labels.add('ongoing');
  return labels.size ? [...labels].sort() : ['unspecified'];
}

function agency(segment) {
  const labels = new Set();
  if (/^\s*(I|we|he|she|they)\b/i.test(segment)) labels.add('actor');
  if (/\b(him|her|them|me|us)\b/i.test(segment)) labels.add('recipient');
  if (/\b(I|we)\s+(saw|heard|noticed|felt|thought|believed|suspected)\b/i.test(segment)) {
    labels.add('experiencer');
  }
  return labels.size ? [...labels].sort() : ['unspecified'];
}

function stylometry(segment) {
  const words = (segment.match(WORD) || []).map((w) => w.toLowerCase());
  if (!words.length) return [];
  const ttr = new Set(words).size / words.length;
  const fnShare =
    words.filter((w) => FUNCTION_WORDS.has(w)).length / words.length;
  // Python format rounds half-even; toFixed rounds half-up.
  const round2 = (value) => {
    const scaled = value * 100;
    const floor = Math.floor(scaled);
    const diff = scaled - floor;
    let rounded;
    if (diff > 0.5) rounded = floor + 1;
    else if (diff < 0.5) rounded = floor;
    else rounded = floor % 2 === 0 ? floor : floor + 1;
    return (rounded / 100).toFixed(2);
  };
  return [
    `type_token_ratio:${round2(ttr)}`,
    `function_word_share:${round2(fnShare)}`,
  ];
}

export function annotateSegment(segment) {
  const annotations = [];
  const words = segment.match(WORD) || [];
  const verbWords = new Set(
    Object.values(VERB_CATEGORIES).flat().map((w) => w.toLowerCase()),
  );
  const push = (category, value) =>
    annotations.push({
      category,
      value,
      annotator_id: 'rule-based-demo',
      confidence: 'low',
    });

  for (const word of words) {
    if (verbWords.has(word.toLowerCase())) {
      push('part_of_speech', `VERB:${word.toLowerCase()}`);
    }
  }
  for (const word of words) {
    for (const category of verbCategories(word, segment)) {
      push('verb_semantics', `${category}:${word.toLowerCase()}`);
    }
  }
  for (const label of agency(segment)) push('agency', label);
  for (const value of stylometry(segment)) push('stylometry', value);
  for (const label of modality(segment)) push('modality', label);
  for (const label of tenseAspect(segment)) push('tense_aspect', label);
  push('source_attribution', sourceAttribution(segment));
  push('evidential_status', 'unavailable');
  return annotations;
}

// --- ingest --------------------------------------------------------

const REQUIRED_FIELDS = ['screenshot_id', 'transcription'];
const TEXT_ALIASES = ['transcription', 'transcribed_text', 'text'];
const HASH_ALIASES = ['file_hash', 'sha256'];

const TIER_LABELS = {
  0: 'no usable screenshot record',
  1: 'screenshot only — secondary evidence',
  2: 'screenshot plus original or full sourced context',
  3: 'original preserved with metadata and full context',
};

function resolveText(record) {
  for (const field of TEXT_ALIASES) {
    const value = record[field] ?? '';
    if (value === '') continue;
    if (typeof value !== 'string') {
      throw new Error(
        `screenshot record ${field} must be text, not ${typeof value}`,
      );
    }
    if (value.trim()) return value;
  }
  return '';
}

function resolveHash(record) {
  for (const field of HASH_ALIASES) {
    const value = String(record[field] ?? '');
    if (value.trim()) return value;
  }
  return '';
}

export function bestEvidenceTier(record) {
  if (!record || typeof record !== 'object' || Array.isArray(record)) {
    throw new Error('screenshot record must be a dict');
  }
  const text = resolveText(record);
  const hasText = Boolean(text.trim());
  const hasHash = Boolean(resolveHash(record).trim());
  const hasMetadata = Boolean(record.has_metadata);
  const isCropped = Boolean(record.is_cropped);
  const originalAvailable = Boolean(record.original_available);
  const fullContext = Boolean(record.full_context);
  const hasSource = Boolean(String(record.source_url ?? '').trim());
  const lower = text.toLowerCase();
  const hearsayFlag =
    ['"said"', 'said ', 'told me', 'they wrote', 'he said', 'she said'].some(
      (marker) => lower.includes(marker),
    ) || text.includes('"');
  const completenessFlag = isCropped || !fullContext;
  const checks = {
    has_text: hasText,
    has_file_hash: hasHash,
    has_metadata: hasMetadata,
    not_cropped: !isCropped,
    original_available: originalAvailable,
    full_context: fullContext,
    has_source_url: hasSource,
  };
  let tier;
  let rationale;
  if (!hasText && !hasHash) {
    tier = 0;
    rationale = 'No transcription and no file hash were supplied.';
  } else if (originalAvailable && hasMetadata && !isCropped && fullContext) {
    tier = 3;
    rationale =
      'Original available, metadata present, not cropped, full ' +
      'context supplied — best evidence satisfied as far as this ' +
      'tool can assess. Admissibility is still for a court.';
  } else if (originalAvailable || (fullContext && hasSource)) {
    tier = 2;
    rationale =
      'An original is available, or the full context is supplied ' +
      'with a source. Preserve the original file.';
  } else {
    tier = 1;
    rationale =
      'Only a copy was supplied, or it is cropped, without ' +
      'metadata, or an excerpt. A screenshot is secondary ' +
      'evidence; preserve the original.';
  }
  return {
    tier,
    tier_label: TIER_LABELS[tier],
    rationale,
    checks,
    hearsay_flag: hearsayFlag,
    hearsay_note: hearsayFlag
      ? 'Flag to review: the text contains quoted or reported ' +
        'speech, which may be hearsay if offered for its truth. ' +
        'Not a finding — purpose matters, and a court decides.'
      : 'No quoted or reported speech detected in the supplied text.',
    completeness_flag: completenessFlag,
    completeness_note: completenessFlag
      ? 'Flag to review: cropped or excerpt-only material may ' +
        'omit context that changes the meaning.'
      : 'No completeness concern flagged in the supplied record.',
  };
}

// Backend ingestion: text submissions only. Unlike the Python CLI,
// there is no image_path to hash on the server; a caller-supplied
// file_hash is recorded as supplied, never verified.
export function parseRecord(record, { enforceMinimum = true } = {}) {
  if (!record || typeof record !== 'object' || Array.isArray(record)) {
    throw new Error('screenshot record must be a dict');
  }
  const missing = REQUIRED_FIELDS.filter((field) => !(field in record));
  for (const field of ['screenshot_id', 'supplied_by', 'source_claim']) {
    if (!String(record[field] ?? '').trim() && !missing.includes(field)) {
      missing.push(field);
    }
  }
  const transcription = resolveText(record);
  if (enforceMinimum && countWords(transcription) < MIN_SAMPLE_WORDS) {
    throw new Error(SAMPLE_TOO_SHORT_MESSAGE);
  }
  if (!transcription.trim() && !missing.includes('transcription')) {
    missing.push('transcription is empty');
  }
  const fileHash = resolveHash(record).trim();
  const segments = transcription.trim() ? splitSegments(transcription) : [];
  return {
    screenshot_id: record.screenshot_id ?? null,
    event_id: record.event_id ?? null,
    supplied_by: record.supplied_by ?? null,
    supplied_at: record.supplied_at ?? null,
    source_claim: record.source_claim ?? null,
    transcription,
    transcription_source:
      'as supplied by the caller — no OCR, no verification',
    word_count: countWords(transcription),
    image_path: null,
    image_missing: false,
    file_hash: fileHash || null,
    file_hash_source: fileHash
      ? 'as supplied by the caller — not checked against a file'
      : null,
    missing: sortedSet(missing),
    best_evidence: bestEvidenceTier({ ...record, file_hash: fileHash }),
    segments: segments.map((segment) => ({
      text: segment,
      annotations: annotateSegment(segment),
    })),
    authenticity:
      'No authenticity claim. This module records what was ' +
      'supplied; it cannot verify that the screenshot is genuine, ' +
      'unedited, or from the source claimed.',
  };
}

// --- explain -------------------------------------------------------

function values(segment, category) {
  const annotations = segment.annotations;
  if (!Array.isArray(annotations)) return [];
  return sortedSet(
    annotations
      .filter(
        (ann) =>
          ann &&
          typeof ann === 'object' &&
          ann.category === category &&
          typeof ann.value === 'string',
      )
      .map((ann) => ann.value),
  );
}

function tierValue(ingested) {
  const tier = (ingested.best_evidence || {}).tier;
  if (!Number.isInteger(tier)) {
    throw new Error(
      'best_evidence tier must be an integer 0-3; ' +
        `got ${pyRepr(tier)} — re-ingest the record to produce a valid file`,
    );
  }
  if (![0, 1, 2, 3].includes(tier)) {
    throw new Error(`best_evidence tier must be 0-3; got ${tier}`);
  }
  return tier;
}

function plainVerbs(valuesList) {
  const rendered = valuesList.map((value) => {
    const idx = value.indexOf(':');
    if (idx >= 0) {
      const category = value.slice(0, idx).replaceAll('_', ' ');
      const word = value.slice(idx + 1);
      return `a ${category} verb, '${word}'`;
    }
    return value;
  });
  if (rendered.length === 1) return rendered[0];
  return rendered.slice(0, -1).join(', ') + ` and ${rendered.at(-1)}`;
}

const MODALITY_WORDS = {
  certain: 'written with certainty markers',
  possible: 'written as possible, not certain',
  intended: 'written as intended action',
  hypothetical: 'written as hypothetical',
};

const segmentsOf = (ingested) => ingested.segments || [];

function actionStructure(ingested) {
  const lines = [];
  for (const segment of segmentsOf(ingested)) {
    const verbs = values(segment, 'verb_semantics');
    const agencyLabels = values(segment, 'agency').filter(
      (a) => a !== 'unspecified',
    );
    const modalityLabels = values(segment, 'modality');
    const parts = [];
    if (verbs.length) {
      parts.push('the action verbs used are ' + plainVerbs(verbs));
    }
    if (agencyLabels.length) {
      parts.push('the agency roles observed are ' + agencyLabels.join(', '));
    }
    if (modalityLabels.length) {
      parts.push(
        'it is ' +
          modalityLabels.map((m) => MODALITY_WORDS[m] || m).join('; '),
      );
    }
    const detail = `In ${pyRepr(segment.text ?? '')}: `;
    lines.push(
      parts.length
        ? detail + parts.join('; ') + '.'
        : detail + 'no action verb or agency pattern was observed.',
    );
  }
  lines.push(
    'Inferred, not established: these readings describe how the ' +
      'account is constructed, not established facts about the writer.',
  );
  return lines;
}

function informationSource(ingested) {
  const lines = [];
  for (const segment of segmentsOf(ingested)) {
    const claims = values(segment, 'source_attribution').filter(
      (c) => c !== 'unknown',
    );
    lines.push(
      claims.length
        ? `In ${pyRepr(segment.text ?? '')}: the information is ` +
            `presented as ${claims.join(', ')}.`
        : `In ${pyRepr(segment.text ?? '')}: no source claim was observed.`,
    );
  }
  lines.push(
    'Inferred, not established: these are readings of how the ' +
      'information is presented, not proof of where it came from.',
  );
  return lines;
}

function evidence(ingested) {
  const tier = ingested.best_evidence || {};
  const lines = [`Best-evidence tier ${tier.tier} — ${tier.tier_label}.`];
  if (ingested.file_hash) {
    const source =
      ingested.file_hash_source ||
      'as supplied by the caller — not checked against a file';
    lines.push(
      `Image file SHA-256 ${source}: ${ingested.file_hash.slice(0, 16)}…`,
    );
  } else {
    lines.push('No image file hash was supplied or computed.');
  }
  lines.push(
    'The verb and source labels above are rule-based demo labels ' +
      'at low confidence (annotator: rule-based-demo). They describe ' +
      'patterns in the wording, not established facts about the writer.',
  );
  lines.push(
    'Nothing in this record independently supports or disputes ' +
      "the claims in the text. Evidential status is 'unavailable' " +
      'for every segment: a claim in the text is a claim, not a ' +
      'corroborated fact.',
  );
  return lines;
}

function uncertainty(ingested) {
  const tier = tierValue(ingested);
  const unknown = [];
  if (ingested.image_missing) {
    unknown.push(
      'Whether the image file exists — the supplied image_path could not be found.',
    );
  }
  if (!ingested.file_hash) {
    unknown.push(
      'Whether the screenshot file is the one described — no hash to check it against.',
    );
  }
  if (tier < 3) {
    unknown.push(
      'Whether the original is preserved with full context — ' +
        `tier ${tier} means the best-evidence record is incomplete.`,
    );
  }
  unknown.push(
    'Whether the transcription matches what the screenshot actually shows — no OCR was run.',
  );
  unknown.push(
    'Whether the screenshot is genuine and unedited — no authenticity claim is made.',
  );
  unknown.push(
    'Whether the claims in the text are true — this tool reads how the account is told, not whether it is true.',
  );
  for (const item of ingested.missing || []) {
    unknown.push(`Missing from the record: ${item}.`);
  }
  return unknown;
}

function nextSteps(ingested) {
  const tier = tierValue(ingested);
  const steps = [];
  if (tier < 3) {
    steps.push(
      'Preserve the original file and obtain the full context of the screenshot.',
    );
  }
  if (!ingested.file_hash) {
    steps.push('Obtain the image file so its hash can be recorded and checked.');
  }
  steps.push(
    'Check the transcription against the screenshot — it was supplied by the caller, not read by this tool.',
  );
  steps.push(
    'Ask the person who wrote it what they meant, rather than assuming from the wording alone.',
  );
  steps.push(
    'If someone is in distress, offer human support — a person, not a ' +
      'linguistic reading. Do not treat this explanation as a judgment ' +
      'about them. In the US, call or text 988 (Suicide and Crisis ' +
      'Lifeline); if there is immediate danger, call 911. See ' +
      'docs/harm-communication.md §5 for the support-first response.',
  );
  return steps;
}

function summary(ingested) {
  const segments = segmentsOf(ingested);
  let said = segments.map((s) => s.text ?? '').filter(Boolean);
  if (!said.length) {
    said = [
      'No transcription segments were supplied, so there is nothing quoted to sum up.',
    ];
  }
  const tier = ingested.best_evidence || {};
  let supplied = ingested.source_claim
    ? `The record was supplied with source claim ${pyRepr(ingested.source_claim)}`
    : 'The record was supplied with no source claim';
  if (ingested.supplied_by) {
    supplied += ` by ${pyRepr(ingested.supplied_by)}`;
  }
  supplied +=
    ` (as supplied, not verified), with ${segments.length} transcribed segment(s).`;
  const known = [
    supplied,
    `Best-evidence tier ${tier.tier}` +
      (tier.tier_label ? ` — ${tier.tier_label}` : '') +
      '.',
  ];
  if (ingested.file_hash) {
    const source =
      ingested.file_hash_source ||
      'as supplied by the caller — not checked against a file';
    known.push(`An image file SHA-256 is recorded (${source}).`);
  } else {
    known.push('No image file hash was supplied or computed.');
  }
  if (Array.isArray(ingested.missing) && ingested.missing.length) {
    known.push(
      'Missing or flagged in the record: ' +
        ingested.missing.map(String).join('; ') +
        '.',
    );
  }
  known.push(
    'Nothing in this record independently supports or disputes ' +
      'the claims in the text.',
  );

  const claims = sortedSet(
    segments.flatMap((s) =>
      values(s, 'source_attribution').filter((c) => c !== 'unknown'),
    ),
  );
  const modalities = sortedSet(segments.flatMap((s) => values(s, 'modality')));
  const verbs = sortedSet(segments.flatMap((s) => values(s, 'verb_semantics')));
  const inferred = [];
  inferred.push(
    claims.length
      ? 'Inferred, not established: across the segments, source ' +
          'claims observed include ' +
          claims.join(', ') +
          ' (readings of the wording, at low confidence; see ' +
          'Information source for which segment carries which claim).'
      : 'Inferred, not established: no source claim was observed ' +
          'in the wording.',
  );
  if (modalities.length) {
    inferred.push(
      'Inferred, not established: across the segments, modality ' +
        'markers observed include ' +
        modalities.map((m) => MODALITY_WORDS[m] || m).join('; ') +
        ' (each marker belongs to its own segment, not the ' +
        'whole account).',
    );
  }
  if (verbs.length) {
    inferred.push(
      'Inferred, not established: across the segments, the ' +
        'action verbs used include ' +
        plainVerbs(verbs) +
        '.',
    );
  }

  const unknown = uncertainty(ingested);
  unknown.push(
    'If someone in this material is in distress, offer human ' +
      'support — in the US, call or text 988; if there is immediate ' +
      'danger, call 911.',
  );
  return { method: SUMMARY_METHOD, said, known, inferred, unknown };
}

function enforceMinimum(ingested) {
  const text =
    segmentsOf(ingested)
      .filter((s) => s && typeof s === 'object')
      .map((s) => String(s.text ?? ''))
      .join(' ') || String(ingested.transcription ?? '');
  if (countWords(text) < MIN_SAMPLE_WORDS) {
    throw new Error(SAMPLE_TOO_SHORT_MESSAGE);
  }
}

const BOTH_SIDES_NOTE = "Both sides, not a verdict: each observed pattern below can be produced by more than one cause. The competing explanations are listed without ranking, ordinary causes first. Probability appears only as calibrated pattern attribution, and only for source labels: calibration pass 1 on synthetic samples scored source attribution accuracy 0.822 (majority-class baseline 0.533; claimed-class-only 0.619; every miss fell to 'unknown'; zero false claims) \u2014 an aggregate synthetic accuracy, not the probability that any label here is right. The other patterns below are uncalibrated observations. There is no probability here about deception, and none about trauma or any diagnosis. This is not a diagnosis.";

// Competing explanations per observed pattern; fixed template text,
// mirrored from screenshot/explain.py. Describes what each cause
// can produce in general, never what produced this text.
const BOTH_SIDES = {
  "source_uncertainty": [
    "Segments whose information source could not be classified",
    "Trauma-consistent: source-monitoring difficulty and fragmented recall can leave the origin of a detail unstated or blurred.",
    "Strategic-consistent: leaving the source unstated can also avoid committing to a checkable origin.",
    "Ordinary causes: the writer may assume the source is obvious, be writing quickly, or be summarising.",
    "What would discriminate: asking how the writer knows each detail, and whether independent records exist."
  ],
  "hearsay": [
    "Hearsay-claimed segments",
    "Trauma-consistent: repeating what others said can fill gaps where direct recall is fragmented or avoided.",
    "Strategic-consistent: attributing a claim to others can also spread it while keeping distance from it.",
    "Ordinary causes: relaying secondhand information is normal communication, especially in group settings.",
    "What would discriminate: naming the original source and checking whether they said it."
  ],
  "inference": [
    "Inference-marked segments",
    "Trauma-consistent: threat-focused interpretation can present conclusions about intent or danger as readings of the situation.",
    "Strategic-consistent: presenting an inference can also steer a reader toward a conclusion without stating it as fact.",
    "Ordinary causes: people routinely infer motives and fill gaps; marking it as inference is ordinary honesty about limits.",
    "What would discriminate: separating what was observed from what was concluded, and testing the conclusion against records."
  ],
  "agency_blur": [
    "Segments with blurred or unclear agency",
    "Trauma-consistent: passive or agentless constructions and pronoun shifts appear in some trauma narratives in small exploratory studies.",
    "Strategic-consistent: omitting who acted can also reduce accountability for an action.",
    "Ordinary causes: passive voice is a normal stylistic choice, common in formal, translated, or hurried writing.",
    "What would discriminate: asking who did what, in order, and comparing with the writer's baseline style."
  ],
  "certainty": [
    "Certainty markers",
    "Trauma-consistent: certainty can rise as an account is retold, including where peripheral details shift over time.",
    "Strategic-consistent: emphatic certainty can also be used to close down questioning.",
    "Ordinary causes: certainty markers are ordinary emphasis and vary by personality, culture, and medium.",
    "What would discriminate: whether certainty tracks checkable detail or grows as detail thins across retellings."
  ],
  "possibility": [
    "Possibility markers",
    "Trauma-consistent: hedging can reflect genuine uncertainty about sequence or detail after a distressing event.",
    "Strategic-consistent: hedging can also keep a claim deniable.",
    "Ordinary causes: hedging is normal politeness and accuracy about uncertain memory.",
    "What would discriminate: whether hedges cluster on checkable claims or spread evenly."
  ],
  "fragmentation": [
    "Short, fragmented segments",
    "Trauma-consistent: fragmented, disorganised narration is described in exploratory trauma-linguistics work.",
    "Strategic-consistent: fragmentation can also withhold connective detail that would make an account checkable.",
    "Ordinary causes: exhaustion, stress, a phone keyboard, time pressure, or a second language all fragment writing.",
    "What would discriminate: the writer's baseline writing under calm conditions, and the medium and conditions of writing."
  ],
  "repetition": [
    "Repeated words or phrases",
    "Trauma-consistent: linguistic repetition is described in exploratory trauma-linguistics work.",
    "Strategic-consistent: repetition can also emphasise a chosen point or pad an account.",
    "Ordinary causes: repetition is ordinary emphasis, and common in speech transcribed as text.",
    "What would discriminate: whether repetition centres on the event or on a persuasive claim, against baseline style."
  ]
};

const ANALYST_FRAME = "Analyst frame \u2014 both sides includes the side doing the analysing: what is your relationship to this account, what outcome do you want, and what would your own writing look like under the same conditions? Your position, baseline, and stake are part of the context that discriminates these explanations. The pattern is not the person, including when the person is you.";

function bothSides(ingested) {
  const segments = (ingested.segments ?? []).filter(
    (s) => s && typeof s === 'object',
  );
  const counts = {};
  for (const key of Object.keys(BOTH_SIDES)) counts[key] = 0;
  for (const segment of segments) {
    const sources = values(segment, 'source_attribution');
    if (!sources.length || (sources.length === 1 && sources[0] === 'unknown')) {
      counts.source_uncertainty += 1;
    }
    if (sources.includes('hearsay claimed')) counts.hearsay += 1;
    if (sources.includes('inference')) counts.inference += 1;
    const agency = values(segment, 'agency');
    if (!agency.length || (agency.length === 1 && agency[0] === 'unspecified')) {
      counts.agency_blur += 1;
    }
    const modality = values(segment, 'modality');
    if (modality.includes('certain')) counts.certainty += 1;
    if (modality.includes('possible')) counts.possibility += 1;
    const words = String(segment.text ?? '').split(/\s+/).filter(Boolean);
    if (words.length > 0 && words.length <= 5) counts.fragmentation += 1;
    const lowered = words.map((w) => w.replace(/^[.,!?;:"']+|[.,!?;:"']+$/g, '').toLowerCase());
    const content = lowered.filter((w) => w.length >= 4);
    const bigrams = lowered.slice(0, -1).map((w, i) => `${w} ${lowered[i + 1]}`);
    if (
      words.length >= 6 &&
      (content.length !== new Set(content).size ||
        bigrams.length !== new Set(bigrams).size)
    ) {
      counts.repetition += 1;
    }
  }
  const patterns = [];
  for (const [key, entry] of Object.entries(BOTH_SIDES)) {
    if (counts[key]) {
      patterns.push({
        pattern: entry[0],
        observed_segments: counts[key],
        explanations: [entry[3], entry[1], entry[2]],
        discriminating_context: entry[4],
      });
    }
  }
  return {
    note: BOTH_SIDES_NOTE,
    analyst_frame: ANALYST_FRAME,
    total_segments: segments.length,
    patterns,
  };
}

export function explain(ingested, { enforceMinimum: enforce = true } = {}) {
  if (!ingested || typeof ingested !== 'object' || Array.isArray(ingested)) {
    throw new Error('ingested record must be a dict');
  }
  const segments = ingested.segments ?? [];
  if (
    !Array.isArray(segments) ||
    !segments.every((s) => s && typeof s === 'object' && !Array.isArray(s))
  ) {
    throw new Error(
      'ingested record segments must be a list of objects; ' +
        're-ingest the record to produce a valid file',
    );
  }
  const bestEvidence = ingested.best_evidence ?? {};
  if (
    !bestEvidence ||
    typeof bestEvidence !== 'object' ||
    Array.isArray(bestEvidence)
  ) {
    throw new Error(
      'ingested record best_evidence must be an object; ' +
        're-ingest the record to produce a valid file',
    );
  }
  if (enforce) enforceMinimum(ingested);
  return {
    screenshot_id: ingested.screenshot_id ?? null,
    principle: PRINCIPLE,
    summary: summary(ingested),
    original_statement: segments.map((s) => s.text ?? ''),
    action_structure: actionStructure(ingested),
    information_source: informationSource(ingested),
    evidence: evidence(ingested),
    narrative_changes: [
      'Only one account was supplied, so no changes between ' +
        'accounts can be shown. Supply a second account to compare.',
    ],
    uncertainty: uncertainty(ingested),
    both_sides: bothSides(ingested),
    next_steps: nextSteps(ingested),
    limits: LIMITS,
    guardrail: GUARDRAIL,
  };
}

const SECTIONS = [
  ['Original statement', 'original_statement'],
  ['Action structure', 'action_structure'],
  ['Information source', 'information_source'],
  ['Evidence', 'evidence'],
  ['Narrative changes', 'narrative_changes'],
  ['Uncertainty', 'uncertainty'],
  ['Next steps', 'next_steps'],
];

export function renderText(explanation) {
  const screenshotId = explanation.screenshot_id || '(no id supplied)';
  const lines = [`Screenshot ${screenshotId}`, ''];
  const sum = explanation.summary;
  if (sum) {
    lines.push('Summary:');
    lines.push(`  ${sum.method || SUMMARY_METHOD}`);
    for (const [label, key] of [
      ['What was said', 'said'],
      ['What is known', 'known'],
      ['What is inferred', 'inferred'],
      ['What remains unknown', 'unknown'],
    ]) {
      lines.push(`  ${label}:`);
      const items = sum[key] || [];
      if (items.length) {
        for (const item of items) lines.push(`    - ${item}`);
      } else {
        lines.push('    - Nothing to show here.');
      }
    }
    lines.push('');
  }
  for (const [heading, key] of SECTIONS) {
    lines.push(`${heading}:`);
    const items = explanation[key] || [];
    if (items.length) {
      for (const item of items) lines.push(`  - ${item}`);
    } else {
      lines.push('  - Nothing to show here.');
    }
    lines.push('');
  }
  const both = explanation.both_sides;
  if (both) {
    lines.push('Both sides — competing explanations, not a verdict:');
    lines.push(`  ${both.note || BOTH_SIDES_NOTE}`);
    for (const entry of both.patterns || []) {
      lines.push(
        `  - ${entry.pattern} (${entry.observed_segments} of ${both.total_segments ?? '?'} segments):`,
      );
      for (const line of entry.explanations) lines.push(`      ${line}`);
      lines.push(`      ${entry.discriminating_context}`);
    }
    lines.push(`  ${both.analyst_frame || ANALYST_FRAME}`);
    lines.push('');
  }
  lines.push(explanation.limits || LIMITS);
  lines.push('');
  lines.push(explanation.guardrail || GUARDRAIL);
  return lines.join('\n') + '\n';
}
