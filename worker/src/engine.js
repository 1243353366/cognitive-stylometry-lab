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

// --- document genre (layer 0) -------------------------------------
//
// JavaScript port of corpus/scripts/document_genre.py. Layer 0 runs
// before the evidentiary layers because the questions differ by
// genre: "how do you know?" is the central question for a witness
// statement and an irrelevant one for "Rotate credentials after
// exposure." Read the Python module's docstring for what this does
// not do — no language model, no training data, no calibration, and
// nothing here is a claim about the writer.
//
// Parity notes, because this file must match the Python output
// exactly: every regex below uses ASCII-explicit lookarounds instead
// of \b (Python's \b is Unicode-aware and JavaScript's is not), every
// line strip uses the Python whitespace class, and the scoring loop
// accumulates in the same order so the floating-point result is
// bit-identical.

export const GENRE_TYPES = [
  'narrative',
  'testimony',
  'policy',
  'procedure',
  'instruction',
  'argument',
  'research',
  'reflection',
];

export const GENRE_FAMILIES = {
  narrative: 'account',
  testimony: 'account',
  policy: 'directive',
  procedure: 'directive',
  instruction: 'directive',
  argument: 'exposition',
  research: 'exposition',
  reflection: 'reflection',
};

const IMPERATIVE_VERBS = new Set(
  (
    'revoke preserve notify rotate document verify log contain escalate avoid use keep ensure confirm ' +
    'review report contact record store delete remove check update enable disable require limit restrict ' +
    'monitor test apply follow treat assume consider close open send share collect retain protect encrypt ' +
    'audit approve reject stop start define describe list name identify assess evaluate establish maintain ' +
    'separate isolate recover restore inform brief note disclose suspend terminate remediate patch'
  ).split(/\s+/),
);

const DIRECTIVE_PREFIXES = new Set(['do', "don't", 'never', 'always']);

const NON_VERB_HEADS = new Set(
  (
    'the a an this that these those it they we i he she you his her their our my its there not of'
  ).split(/\s+/),
);

const BULLET = /^[ \t]*([-*\u2022\u2023\u00b7]|[0-9]{1,2}[.)])[ \t]+/;
const HEADING_MARK = /^[ \t]*#{1,6}[ \t]+/;
const WORD_RE = /[A-Za-z']+/g;
const ASCII_EDGE = '[A-Za-z0-9_]';
const ASCII_LETTERS = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ';

const TOKEN_GROUPS = {
  first_person: ['i', 'my', 'me', 'myself', "i'm", "i've", "i'd", "i'll"],
  second_person: ['you', 'your', 'yours', 'yourself', "you're", "you'll", "you've"],
  deontic: [
    'should', 'must', 'shall', 'required', 'ensure', 'never', 'always',
    'mandatory', 'obligated', 'prohibited',
  ],
  perception: [
    'saw', 'heard', 'noticed', 'felt', 'watched', 'observed', 'smelled',
    'smelt', 'touched', 'looked', 'listened',
  ],
  sequence: [
    'then', 'after', 'later', 'next', 'before', 'while', 'during',
    'eventually', 'afterwards', 'finally', 'meanwhile',
  ],
  reported: ['said', 'told', 'stated', 'claimed', 'mentioned', 'alleged'],
  argument: [
    'because', 'therefore', 'thus', 'hence', 'however', 'moreover',
    'furthermore', 'consequently', 'implies', 'suggests', 'conclusion',
    'premise', 'whereas',
  ],
  research: [
    'study', 'studies', 'research', 'literature', 'dataset', 'hypothesis',
    'findings', 'methodology', 'citation', 'abstract', 'peer', 'empirical',
  ],
  abstract: [
    'authorization', 'authorisation', 'boundary', 'boundaries', 'evidence',
    'risk', 'control', 'framework', 'policy', 'procedure', 'process',
    'requirement', 'governance', 'retention', 'incident', 'escalation',
    'credential', 'credentials', 'stakeholder', 'stakeholders', 'protocol',
    'compliance', 'scope', 'permission', 'permissions', 'disclosure',
    'integrity', 'custody', 'accountability', 'responsibility', 'authority',
    'oversight', 'containment',
  ],
};

const PAST_VERBS = new Set(
  (
    'saw heard was were had went did noticed felt told found watched observed remember remembered said ' +
    'knew thought realized realised learned learnt came got took left arrived met spoke asked wrote read ' +
    'called texted sent tried started began decided'
  ).split(/\s+/),
);

const PHRASE_GROUPS = {
  reflection: [
    'i tend to', 'i have been', "i've been", 'i notice', 'i wonder',
    'i think', 'i realise', 'i realize', 'looking back', 'in hindsight',
    'i keep', 'i find myself', 'i am trying', "i'm trying", 'over time',
  ],
  argument: [
    'on the other hand', 'which means', 'in other words', 'for example',
    'for instance', 'as a result',
  ],
  research: [
    'et al', 'according to', 'research shows', 'studies show',
    'for further reading',
  ],
};

// (feature, weight, scale). A term contributes weight *
// min(feature / scale, 1); negative weights are counter-evidence.
const GENRE_WEIGHTS = {
  narrative: [
    ['past_first_person', 0.9, 0.03],
    ['perception', 0.5, 0.02],
    ['first_person', 0.4, 0.06],
    ['sequence', 0.3, 0.03],
    ['bullet', -0.4, 0.3],
    ['imperative', -0.3, 0.3],
  ],
  testimony: [
    ['past_first_person', 0.9, 0.03],
    ['perception', 0.5, 0.02],
    ['reported', 0.5, 0.02],
    ['first_person', 0.2, 0.06],
    ['bullet', -0.4, 0.3],
    ['imperative', -0.3, 0.3],
  ],
  policy: [
    ['imperative', 1.2, 0.35],
    ['deontic', 0.9, 0.02],
    ['abstract', 0.7, 0.03],
    ['heading', 0.4, 0.25],
    ['bullet', 0.3, 0.35],
    ['past_first_person', -0.8, 0.02],
    ['first_person', -0.6, 0.04],
  ],
  procedure: [
    ['imperative', 1.1, 0.4],
    ['bullet', 0.8, 0.4],
    ['sequence', 0.6, 0.03],
    ['abstract', 0.5, 0.04],
    ['heading', 0.3, 0.3],
    ['past_first_person', -0.8, 0.02],
  ],
  instruction: [
    ['imperative', 1.0, 0.3],
    ['second_person', 1.0, 0.03],
    ['bullet', 0.5, 0.3],
    ['deontic', 0.4, 0.03],
    ['past_first_person', -0.6, 0.02],
  ],
  argument: [
    ['argument', 0.9, 0.02],
    ['abstract', 0.5, 0.04],
    ['heading', 0.3, 0.3],
    ['deontic', 0.2, 0.03],
    ['bullet', -0.5, 0.3],
  ],
  research: [
    ['research', 1.0, 0.02],
    ['abstract', 0.5, 0.03],
    ['heading', 0.4, 0.25],
    ['argument', 0.2, 0.03],
    ['first_person', -0.3, 0.06],
  ],
  reflection: [
    ['reflection', 1.1, 0.015],
    ['first_person', 0.8, 0.05],
    ['past_first_person', 0.4, 0.03],
    ['sequence', 0.3, 0.03],
    ['perception', -0.5, 0.02],
    ['reported', -0.5, 0.02],
    ['imperative', -0.5, 0.3],
    ['abstract', -0.4, 0.04],
  ],
};

const GENRE_SATURATION = 1.5;
const MIN_BLOCK_WORDS = 20;

const GENRE_METHOD =
  'Layer 0 genre read: a weighted rule set over surface form only ' +
  '(bullet and heading density, imperative mood, pronoun and modal ' +
  'counts, phrase markers). No language model, no training data, ' +
  'no calibration. It says what kind of text this looks like, so ' +
  'the evidentiary readings below can be chosen to fit.';

// Python str.strip() with the default character set: the same class
// used for countWords, so a line strips identically on both sides.
const PY_EDGE_WS = /^[\t\n\v\f\r \u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\t\n\v\f\r \u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/g;

const pyStrip = (value) => String(value ?? '').replace(PY_EDGE_WS, '');

const pySplit = (value) =>
  String(value ?? '').split(WHITESPACE).filter((part) => part !== '');

// Two decimals, half-even, matching Python's round(x, 2). The
// stylometry layer already relies on this rule; it lives here now so
// the genre scores use the same one.
function round2(value) {
  const scaled = value * 100;
  const floor = Math.floor(scaled);
  const diff = scaled - floor;
  let rounded;
  if (diff > 0.5) rounded = floor + 1;
  else if (diff < 0.5) rounded = floor;
  else rounded = floor % 2 === 0 ? floor : floor + 1;
  return rounded / 100;
}

function phraseCount(lowered, phrase) {
  const pattern = new RegExp(
    '(?<!' + ASCII_EDGE + ')' + phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?!' + ASCII_EDGE + ')',
    'g',
  );
  const found = lowered.match(pattern);
  return found ? found.length : 0;
}

export function stripMarker(line) {
  return pyStrip(String(line ?? '').replace(BULLET, ''));
}

export function directiveVerb(line) {
  const body = stripMarker(line);
  if (!body) return '';
  const tokens = (body.match(WORD_RE) || []).map((token) => token.toLowerCase());
  if (!tokens.length) return '';
  const first = tokens[0];
  if (DIRECTIVE_PREFIXES.has(first) && tokens.length > 1) {
    let index = 1;
    if (tokens[index] === 'not' && tokens.length > 2) index = 2;
    const candidate = tokens[index];
    if (NON_VERB_HEADS.has(candidate) || DIRECTIVE_PREFIXES.has(candidate)) {
      return '';
    }
    return candidate;
  }
  if (IMPERATIVE_VERBS.has(first)) {
    if (tokens.length > 1 && tokens[1] === 'of') return '';
    return first;
  }
  return '';
}

const isAsciiUpper = (char) => char >= 'A' && char <= 'Z';

export function isHeading(line) {
  if (HEADING_MARK.test(line)) return true;
  const body = stripMarker(line);
  if (!body || pySplit(body).length > 8) return false;
  if ('.!?,;:'.includes(body[body.length - 1])) return false;
  const letters = [...body].filter((char) => ASCII_LETTERS.includes(char));
  if (!letters.length) return false;
  if (letters.every(isAsciiUpper)) return true;
  const words = body.match(WORD_RE) || [];
  if (words.length < 2) return false;
  const titled = words.filter((word) => isAsciiUpper(word[0])).length;
  return titled / words.length >= 0.6;
}

function genreSignals(text) {
  const raw = String(text ?? '');
  const lines = raw.split('\n').filter((line) => pyStrip(line) !== '');
  const lowered = raw.toLowerCase();
  const tokens = (raw.match(WORD_RE) || []).map((token) => token.toLowerCase());
  const counts = {
    lines: lines.length,
    bullet_lines: 0,
    heading_lines: 0,
    imperative_lines: 0,
    question_lines: 0,
    word_tokens: tokens.length,
  };
  for (const line of lines) {
    if (BULLET.test(line)) counts.bullet_lines += 1;
    if (isHeading(line)) counts.heading_lines += 1;
    if (directiveVerb(line)) counts.imperative_lines += 1;
    if (pyStrip(line).endsWith('?')) counts.question_lines += 1;
  }
  const features = {
    bullet: share(counts.bullet_lines, counts.lines),
    heading: share(counts.heading_lines, counts.lines),
    imperative: share(counts.imperative_lines, counts.lines),
    question: share(counts.question_lines, counts.lines),
  };
  const wordTotal = counts.word_tokens;
  for (const [name, group] of Object.entries(TOKEN_GROUPS)) {
    const set = new Set(group);
    features[name] = share(
      tokens.filter((token) => set.has(token)).length,
      wordTotal,
    );
  }
  let pastFirstPerson = 0;
  for (let index = 0; index + 1 < tokens.length; index += 1) {
    if (
      (tokens[index] === 'i' || tokens[index] === 'we') &&
      PAST_VERBS.has(tokens[index + 1])
    ) {
      pastFirstPerson += 1;
    }
  }
  features.past_first_person = share(pastFirstPerson, wordTotal);
  for (const [name, phrases] of Object.entries(PHRASE_GROUPS)) {
    let total = 0;
    for (const phrase of phrases) total += phraseCount(lowered, phrase);
    features[name] = share(total, wordTotal);
  }
  return { counts, features };
}

function share(count, total) {
  return total ? count / total : 0;
}

function scoreGenre(features, table) {
  let raw = 0;
  for (const [feature, weight, scale] of table) {
    const term = Math.min((features[feature] || 0) / scale, 1);
    raw += weight * term;
  }
  if (raw < 0) raw = 0;
  return round2(raw / (raw + GENRE_SATURATION));
}

function rankedGenres(text) {
  const { features } = genreSignals(text);
  const scored = GENRE_TYPES.map((genre) => ({
    genre,
    score: scoreGenre(features, GENRE_WEIGHTS[genre]),
  }));
  return scored.sort(
    (a, b) =>
      b.score - a.score || GENRE_TYPES.indexOf(a.genre) - GENRE_TYPES.indexOf(b.genre),
  );
}

function genreBlocks(text) {
  const blocks = [];
  let current = [];
  for (const line of String(text ?? '').split('\n')) {
    if (pyStrip(line) !== '') current.push(line);
    else if (current.length) {
      blocks.push(current.join('\n'));
      current = [];
    }
  }
  if (current.length) blocks.push(current.join('\n'));
  const kept = [];
  blocks.forEach((block, index) => {
    const { counts } = genreSignals(block);
    if (counts.word_tokens < MIN_BLOCK_WORDS) return;
    const blockRanked = rankedGenres(block);
    const blockPrimary = blockRanked[0];
    const other = blockRanked.filter(
      (entry) => GENRE_FAMILIES[entry.genre] !== GENRE_FAMILIES[blockPrimary.genre],
    );
    const margin = round2(blockPrimary.score - (other.length ? other[0].score : 0));
    kept.push({
      index,
      word_tokens: counts.word_tokens,
      primary: blockPrimary.genre,
      score: blockPrimary.score,
      confidence: confidenceFor(blockPrimary.score, margin, counts.word_tokens),
    });
  });
  return kept;
}

function confidenceFor(top, margin, words) {
  if (top >= 0.45 && margin >= 0.2 && words >= 150) return 'high';
  if (top >= 0.3 && margin >= 0.08) return 'moderate';
  return 'low';
}

function openGates() {
  return {
    source_provenance: 'applied',
    agency_omission: 'applied',
    imperative_action: 'applied',
  };
}

function gatesFor(primary, mixed) {
  if (mixed) return openGates();
  if (GENRE_FAMILIES[primary] === 'directive') {
    return {
      source_provenance: 'suppressed',
      agency_omission: 'suppressed',
      imperative_action: 'applied',
    };
  }
  return openGates();
}

function genreNotes(primary, confidence, mixed, blocks) {
  const notes = [];
  if (GENRE_FAMILIES[primary] === 'directive' && !mixed) {
    notes.push(
      'Directive genre. Actor omission is the convention of policy and ' +
        "procedural writing \u2014 'rotate credentials' addresses the operator " +
        'implicitly \u2014 so agency omission is not counted as a signal here, ' +
        'and source attribution is not applied to directive segments. A ' +
        "missing 'how do you know?' is not a finding in a document that was " +
        'never making a provenance claim.',
    );
  }
  if (primary === 'narrative' || primary === 'testimony') {
    notes.push(
      'Account genre. Agency, source attribution, and evidence specificity ' +
        "are the readings that apply: for a witness statement, 'how do you " +
        "know?' is the central question.",
    );
  }
  if (primary === 'reflection') {
    notes.push(
      'Reflective genre. Provenance questions apply only where the text ' +
        "makes a claim about the world; 'I tend to overcomplicate things' has " +
        'no source to attribute.',
    );
  }
  if (primary === 'argument' || primary === 'research') {
    notes.push(
      'Exposition genre. Claim and support are the readings that apply: what ' +
        'is asserted, what is offered for it, and what is left unsupported.',
    );
  }
  if (mixed) {
    const parts = blocks.map(
      (block) =>
        `block ${block.index} ${block.primary} (${block.word_tokens} words)`,
    );
    notes.push(
      'Mixed document: the blocks do not share one genre (' +
        parts.join('; ') +
        '). No document-level gate is applied, because the parts disagree. ' +
        'Directive segments are still gated individually, and each part should ' +
        'be read on its own terms rather than under one evidentiary frame.',
    );
  }
  if (confidence === 'low') {
    notes.push(
      'Low confidence. The surface signals are weak or in conflict, so the ' +
        'gates below are defaults, not findings.',
    );
  }
  notes.push(
    'Narrative and testimony are separated only by reported speech and sequence ' +
      'markers, so expect those two to be confused on short or dialogue-heavy text.',
  );
  notes.push(
    'Genre is a property of a text, not of the writer. A misclassification ' +
      'changes which questions get asked, not what is true.',
  );
  return notes;
}

export function classifyGenre(text, { includeBlocks = true } = {}) {
  const { counts } = genreSignals(text);
  if (counts.word_tokens === 0) {
    return {
      layer: '0 \u2014 document genre',
      method: GENRE_METHOD,
      primary: 'unclassified',
      confidence: 'low',
      mixed: false,
      scores: [],
      signals: counts,
      blocks: [],
      gates: openGates(),
      notes: [
        'No word tokens were found, so no genre reading was possible. ' +
          'Every reading below stays open by default rather than being ' +
          'switched off on a guess.',
      ],
      runner_up: { genre: 'unclassified', score: 0 },
      margin: 0,
    };
  }

  const ordered = rankedGenres(text);
  const blocks = includeBlocks ? genreBlocks(text) : [];
  const families = new Set(blocks.map((block) => GENRE_FAMILIES[block.primary]));
  const mixed = families.size >= 2;

  let primary = ordered[0].genre;
  const vote = {};
  if (mixed) {
    for (const block of blocks) {
      const family = GENRE_FAMILIES[block.primary];
      vote[family] = (vote[family] || 0) + block.word_tokens;
    }
    const leadFamily = Object.entries(vote).sort(
      (a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0),
    )[0][0];
    if (GENRE_FAMILIES[primary] !== leadFamily) {
      primary = ordered.find(
        (entry) => GENRE_FAMILIES[entry.genre] === leadFamily,
      ).genre;
    }
  }

  const top = ordered.find((entry) => entry.genre === primary).score;
  const family = GENRE_FAMILIES[primary];
  const otherFamily = ordered.filter(
    (entry) => GENRE_FAMILIES[entry.genre] !== family,
  );
  const runner = otherFamily.length ? otherFamily[0] : { genre: 'unclassified', score: 0 };
  let margin = round2(top - runner.score);
  if (mixed && Object.keys(vote).length) {
    const total = Object.values(vote).reduce((sum, value) => sum + value, 0);
    const shares = Object.values(vote).sort((a, b) => b - a);
    const lead = shares[0];
    const following = shares.length > 1 ? shares[1] : 0;
    margin = total ? round2((lead - following) / total) : 0;
  }
  let confidence = confidenceFor(top, margin, counts.word_tokens);
  if (mixed && confidence === 'high') confidence = 'moderate';

  return {
    layer: '0 \u2014 document genre',
    method: GENRE_METHOD,
    primary,
    confidence,
    mixed,
    scores: ordered
      .filter((entry) => entry.score > 0)
      .map((entry) => ({ genre: entry.genre, score: entry.score })),
    signals: counts,
    blocks,
    gates: gatesFor(primary, mixed),
    notes: genreNotes(primary, confidence, mixed, blocks),
    runner_up: { genre: runner.genre, score: runner.score },
    margin,
  };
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
  // 'heard' joins epistemic only in 'heard that' context (verbCategories).
  epistemic: ['learned', 'discovered'],
};

// Verb abstraction after Semin & Fiedler's linguistic category
// model; disclosed heuristic mapping, not validated LCM coding.
// Pronoun reference is observed textual positioning only: a low
// first-person-singular share is not a deception/trauma/diagnosis
// reading. See docs/stylometry-action-pronouns.md.
const VERB_ABSTRACTION = {
  descriptive_action: ['physical_action', 'movement'],
  interpretive_action: ['communication', 'causation', 'intentionality'],
  state: ['mental_state', 'perception', 'epistemic'],
};

const PRONOUN_CLASSES = {
  first_person_singular: [
    'i', 'me', 'my', 'mine', 'myself', "i'm", "i've", "i'll", "i'd",
  ],
  first_person_plural: [
    'we', 'us', 'our', 'ours', 'ourselves',
    "we're", "we've", "we'll", "we'd", "let's",
  ],
  second_person: [
    'you', 'your', 'yours', 'yourself', 'yourselves',
    "you're", "you've", "you'll", "you'd", "y'all",
  ],
  third_person: [
    'he', 'she', 'they', 'him', 'her', 'them', 'his', 'hers',
    'their', 'theirs', 'himself', 'herself', 'themselves', 'themself',
    "he's", "she's", "they're", "they've", "they'll", "they'd",
    "he'll", "she'll",
  ],
  impersonal: ['it', 'its', 'itself', "it's", "it'll", 'one', "one's", 'oneself'],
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
    // Word boundaries: substring matching fired on life/mighty/unplanned.
    if (markers.some((marker) => new RegExp(`\\b${marker}(?:n't)?\\b`).test(lower))) found.add(label);
  }
  return [...found].sort();
}

function sourceAttribution(segment) {
  const speech = '(said|told|reported|whispered|replied|added)';
  if (new RegExp(`["“'][^"”']*\\b(I|we)\\s+(saw|heard|noticed|felt)\\b[^"”']*["”']\\s*,?\\s*\\w+\\s+${speech}\\b`, 'i').test(segment)) {
    return 'hearsay claimed';
  }
  if (new RegExp(`\\b\\w+\\s+${speech}\\b[^"“']*["“'][^"”']*\\b(I|we)\\s+(saw|heard|noticed|felt)\\b`, 'i').test(segment)) {
    return 'hearsay claimed';
  }
  if (/^\s*(what if|suppose)\b[^.!?]*\b(I|we)\s+(saw|heard|noticed|felt)\b/i.test(segment)) {
    return 'unknown';
  }
  if (/^\s*if\b[^.!?]*\b(I|we)\s+(saw|heard|noticed|felt)\b[^.!?]*\b(tomorrow|would)\b/i.test(segment)) {
    return 'unknown';
  }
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
  const words = (segment.replace(/\u2019/g, "'").match(WORD) || [])
    .map((w) => w.toLowerCase().replace(/^'+|'+$/g, ''))
    .filter(Boolean);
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
  const words = (segment.replace(/\u2019/g, "'").match(WORD) || [])
    .map((w) => w.replace(/^'+|'+$/g, ''))
    .filter(Boolean);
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
  for (const word of words) {
    const lower = word.toLowerCase();
    const cats = verbCategories(word, segment);
    for (const [level, categories] of Object.entries(VERB_ABSTRACTION)) {
      if (categories.some((c) => cats.includes(c))) {
        push('verb_abstraction', `${level}:${lower}`);
      }
    }
  }
  for (const word of words) {
    const lower = word.toLowerCase();
    for (const [pronounClass, forms] of Object.entries(PRONOUN_CLASSES)) {
      if (forms.includes(lower)) {
        push('pronoun_reference', `${pronounClass}:${lower}`);
      }
    }
  }
  for (const label of agency(segment)) push('agency', label);
  // Structure: a heading is not a sentence, so no action, agency, or
  // source reading applies to it. Imperative mood: the head verb of a
  // directive, if the segment reads as one. Both are emitted as their
  // own layers so the gates can use them without re-parsing the text.
  if (isHeading(segment)) push('structure', 'heading');
  const headVerb = directiveVerb(segment);
  if (headVerb) {
    push('clause_mood', 'imperative');
    push('directive_verb', headVerb);
  }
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
    // Layer 0. What kind of writing this is, read before any
    // evidentiary layer runs, over the whole transcription.
    document_genre: classifyGenre(transcription),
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

function genreOf(ingested) {
  const genre = ingested.document_genre;
  if (genre && typeof genre === 'object' && genre.primary) return genre;
  const text =
    segmentsOf(ingested)
      .filter((segment) => segment && typeof segment === 'object')
      .map((segment) => String(segment.text ?? ''))
      .join('\n') || String(ingested.transcription ?? '');
  return classifyGenre(text);
}

// Fails open: a record with no genre, no gates, or an unrecognised
// gate value gets the reading applied. A missing field must never
// switch analysis off silently. Only an explicit "suppressed"
// suppresses.
const gate = (ingested, reading) => {
  const gates = genreOf(ingested).gates;
  if (!gates || typeof gates !== 'object') return true;
  return gates[reading] !== 'suppressed';
};

const isDirective = (segment) => values(segment, 'clause_mood').includes('imperative');

const isHeadingSegment = (segment) => values(segment, 'structure').includes('heading');

const directiveHead = (segment) => values(segment, 'directive_verb')[0] || '';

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
    if (isHeadingSegment(segment) && !isDirective(segment)) {
      lines.push(
        detail +
          'this is a heading, not a sentence, so no action or ' +
          'agency reading applies to it.',
      );
      continue;
    }
    if (isDirective(segment)) {
      const head = directiveHead(segment);
      parts.unshift(
        'this is a directive, not a narrated act \u2014 ' +
          (head ? `the action is ${pyRepr(head)}, ` : '') +
          'the actor is left implicit because the instruction is ' +
          'what matters, not who carries it out',
      );
    }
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
    if (isHeadingSegment(segment) && !isDirective(segment)) {
      lines.push(
        `In ${pyRepr(segment.text ?? '')}: this is a heading, not a ` +
          'claim, so no source attribution is applied to it.',
      );
    } else if (isDirective(segment) || !gate(ingested, 'source_provenance')) {
      lines.push(
        `In ${pyRepr(segment.text ?? '')}: no source claim was ` +
          'observed, and none is expected \u2014 this reads as a ' +
          'directive or policy statement, which does not make a ' +
          'provenance claim, so source attribution is not applied ' +
          'to it.',
      );
    } else {
      lines.push(
        claims.length
          ? `In ${pyRepr(segment.text ?? '')}: the information is ` +
              `presented as ${claims.join(', ')}.`
          : `In ${pyRepr(segment.text ?? '')}: no source claim was observed.`,
      );
    }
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
      : !gate(ingested, 'source_provenance')
        ? 'Inferred, not established: source attribution was not ' +
          'applied to this record. It reads as a directive document, ' +
          'which states what should happen rather than how anything ' +
          'is known, so a missing source claim here is the form, not ' +
          'a gap.'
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

const BOTH_SIDES_NOTE = "Both sides, not a verdict: each observed pattern below can be produced by more than one cause. The competing explanations are listed without ranking, ordinary causes first. Probability appears only as calibrated pattern attribution, and only for source labels: calibration pass 2 on synthetic samples scored source attribution accuracy 0.650 (majority-class baseline 0.400; claimed-class-only 0.417; every miss fell to 'unknown'; zero false claims) \u2014 an aggregate synthetic accuracy, not the probability that any label here is right. The other patterns below are uncalibrated observations. There is no probability here about deception, and none about trauma or any diagnosis. This is not a diagnosis.";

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
  ],
  "directive": [
    "Segments stated as directives (imperative, actor omitted by convention)",
    "Not applicable here: an omitted actor in an imperative is a grammatical convention of policy and procedural writing, not a narrative feature, so this pattern is not read as trauma-consistent.",
    "Not applicable here: the same convention means it is not read as evidence of strategic distancing either.",
    "Ordinary cause: directives name the action and leave the actor implicit \u2014 'rotate credentials' addresses whoever is running the procedure. The omission is the form working as intended.",
    "What would discriminate: whether the surrounding text names the actor where it matters. If the document is directive throughout, actor omission carries no signal at all."
  ],
  "heading": [
    "Heading lines (structure, not sentences)",
    "Not applicable here: a heading carries no agency or source claim to read.",
    "Not applicable here: the same applies.",
    "Ordinary cause: a heading labels the section under it. It is not a sentence, so an omitted actor in it means nothing.",
    "What would discriminate: whether the section under the heading makes claims, and how it supports them."
  ]
};

const ANALYST_FRAME = "Analyst frame \u2014 both sides includes the side doing the analysing: what is your relationship to this account, what outcome do you want, and what would your own writing look like under the same conditions? Your position, baseline, and stake are part of the context that discriminates these explanations. The pattern is not the person, including when the person is you.";

function bothSides(ingested) {
  const segments = (ingested.segments ?? []).filter(
    (s) => s && typeof s === 'object',
  );
  const counts = {};
  for (const key of Object.keys(BOTH_SIDES)) counts[key] = 0;
  // Two of these counters used to count silence: an omitted actor in a
  // policy bullet was scored as blurred agency, and a directive was
  // scored as a segment that failed to state a source. Both are the
  // convention of the form, so they are gated on genre here and
  // reported as their own patterns instead.
  const sourceApplies = gate(ingested, 'source_provenance');
  const agencyApplies = gate(ingested, 'agency_omission');
  for (const segment of segments) {
    const directive = isDirective(segment);
    const heading = isHeadingSegment(segment) && !directive;
    const sources = values(segment, 'source_attribution');
    if (directive) {
      counts.directive += 1;
    } else if (heading) {
      counts.heading += 1;
    } else if (
      sourceApplies &&
      (!sources.length || (sources.length === 1 && sources[0] === 'unknown'))
    ) {
      counts.source_uncertainty += 1;
    }
    if (sources.includes('hearsay claimed')) counts.hearsay += 1;
    if (sources.includes('inference')) counts.inference += 1;
    const agency = values(segment, 'agency');
    if (
      !directive &&
      !heading &&
      agencyApplies &&
      (!agency.length || (agency.length === 1 && agency[0] === 'unspecified'))
    ) {
      counts.agency_blur += 1;
    }
    const modality = values(segment, 'modality');
    if (modality.includes('certain')) counts.certainty += 1;
    if (modality.includes('possible')) counts.possibility += 1;
    const words = String(segment.text ?? '').split(/\s+/).filter(Boolean);
    // A four-word bullet is the form, not fragmentation: "Do not
    // delete logs." is complete. Only prose segments are counted.
    if (words.length > 0 && words.length <= 5 && !directive && !heading) {
      counts.fragmentation += 1;
    }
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

const PROFILE_NOTE =
  'Writing-pattern profile: strengths and weaknesses of this ' +
  'sample as writing, stacked across the observed patterns. It ' +
  'profiles the text supplied, not the person who supplied it: ' +
  'no diagnosis, no credibility score, and no probability ' +
  'about deception, trauma, or any condition, and inferred patterns are never ' +
  'upgraded to known. Genre limits apply: where the genre ' +
  'suppresses a reading, that layer is listed as not assessed ' +
  'rather than scored.';

const PRONOUN_CLASS_NAMES = [
  'first_person_singular', 'first_person_plural', 'second_person',
  'third_person', 'impersonal',
];
const VERB_CATEGORY_NAMES = [
  'physical_action', 'communication', 'mental_state', 'causation',
  'movement', 'intentionality', 'perception', 'epistemic',
];
const ABSTRACTION_LEVEL_NAMES = [
  'descriptive_action', 'interpretive_action', 'state',
];

function annotationCounts(segment, category) {
  const counts = {};
  const annotations = segment.annotations || [];
  if (!Array.isArray(annotations)) return counts;
  for (const ann of annotations) {
    if (
      ann && typeof ann === 'object' &&
      ann.category === category &&
      typeof ann.value === 'string' && ann.value.includes(':')
    ) {
      const prefix = ann.value.split(':')[0];
      counts[prefix] = (counts[prefix] || 0) + 1;
    }
  }
  return counts;
}

function shareRound4(count, total) {
  // Integer half-even rounding, matching Python exactly on ties.
  const numerator = count * 10000;
  let quotient = Math.floor(numerator / total);
  const remainder = numerator - quotient * total;
  if (
    2 * remainder > total ||
    (2 * remainder === total && quotient % 2 === 1)
  ) {
    quotient += 1;
  }
  return quotient / 10000;
}

function stylometryLayer(prose, directiveFamily) {
  if (directiveFamily) {
    return {
      status: 'not_assessed',
      genre_gate: 'suppressed_directive',
      observed: null,
      inferred: [],
      unknown: [
        'Pronoun and action-verb distribution: not assessed ' +
          '\u2014 directive genre, where omitted actors are the ' +
          'convention of the form.',
      ],
    };
  }
  const pronouns = Object.fromEntries(
    PRONOUN_CLASS_NAMES.map((n) => [n, 0]),
  );
  const verbs = Object.fromEntries(VERB_CATEGORY_NAMES.map((n) => [n, 0]));
  const abstraction = Object.fromEntries(
    ABSTRACTION_LEVEL_NAMES.map((n) => [n, 0]),
  );
  let displaced = 0;
  let experiencer = 0;
  for (const segment of prose) {
    const segPronouns = annotationCounts(segment, 'pronoun_reference');
    for (const name of PRONOUN_CLASS_NAMES) {
      pronouns[name] += segPronouns[name] || 0;
    }
    const segVerbs = annotationCounts(segment, 'verb_semantics');
    for (const name of VERB_CATEGORY_NAMES) verbs[name] += segVerbs[name] || 0;
    const segAbs = annotationCounts(segment, 'verb_abstraction');
    for (const name of ABSTRACTION_LEVEL_NAMES) {
      abstraction[name] += segAbs[name] || 0;
    }
    const action =
      (segAbs.descriptive_action || 0) + (segAbs.interpretive_action || 0);
    const firstPerson =
      (segPronouns.first_person_singular || 0) +
      (segPronouns.first_person_plural || 0);
    if ((segPronouns.third_person || 0) && action && !firstPerson) {
      displaced += 1;
    }
    if (values(segment, 'agency').includes('experiencer')) experiencer += 1;
  }
  const totalPronouns = Object.values(pronouns).reduce((a, b) => a + b, 0);
  const share = (name) =>
    totalPronouns ? shareRound4(pronouns[name], totalPronouns) : null;
  return {
    status: 'assessed',
    genre_gate: 'applied',
    observed: {
      prose_segments: prose.length,
      pronoun_counts: pronouns,
      pronoun_total: totalPronouns,
      first_person_singular_share_of_pronouns: share(
        'first_person_singular',
      ),
      third_person_share_of_pronouns: share('third_person'),
      action_verb_counts: verbs,
      verb_abstraction_counts: abstraction,
      third_person_action_segments: displaced,
      first_person_experiencer_segments: experiencer,
    },
    inferred: [
      'Pronoun distribution and verb abstraction describe how ' +
        'the text positions actors and actions. Competing ' +
        'explanations, ordinary first: genre convention and ' +
        'audience; fictional or mythic framing, where action is ' +
        'displaced into character (see ' +
        'docs/fiction-myth-medium.md); emotion regulation, ' +
        'where reduced first-person language is associated in ' +
        'experiments with successful regulation; ordinary focus ' +
        'on other people; and only among others, distancing ' +
        'from the account. No explanation is selected.',
    ],
    unknown: [
      'Whether any distribution reflects deception, trauma, ' +
        'diagnosis, sincerity, or credibility: unknown, and not ' +
        'estimated. Within-person comparison under comparable ' +
        'genre and audience would be needed before a shift ' +
        'means anything at all.',
    ],
  };
}

function writingProfile(ingested) {
  const segments = segmentsOf(ingested).filter(
    (s) => s && typeof s === 'object',
  );
  const genre = genreOf(ingested);
  const sourceApplies = gate(ingested, 'source_provenance');
  const agencyApplies = gate(ingested, 'agency_omission');
  const prose = segments.filter(
    (s) => !isDirective(s) && !isHeadingSegment(s),
  );
  const strengths = [];
  const weaknesses = [];
  const notAssessed = [];
  if (sourceApplies && prose.length) {
    const marked = prose.filter((s) => {
      const v = values(s, 'source_attribution');
      return v.length && !(v.length === 1 && v[0] === 'unknown');
    }).length;
    if (marked) {
      strengths.push(
        `Source marking present in ${marked} of ${prose.length} ` +
          'prose segments: how information was obtained is ' +
          'stated, which lets a reader weigh it.',
      );
    }
    const unmarked = prose.length - marked;
    if (unmarked) {
      weaknesses.push(
        `Source unmarked in ${unmarked} of ${prose.length} prose ` +
          'segments: firsthand, hearsay, and inference cannot ' +
          'be separated there.',
      );
    }
  } else if (!sourceApplies) {
    notAssessed.push(
      'Source marking: not assessed \u2014 directive genre, where ' +
        "source claims are not the form's job.",
    );
  }
  if (agencyApplies && prose.length) {
    const named = prose.filter((s) =>
      values(s, 'agency').includes('actor'),
    ).length;
    if (named) {
      strengths.push(
        `Agency named in ${named} of ${prose.length} prose ` +
          'segments: who acted is stated.',
      );
    }
    const blurred = prose.length - named;
    if (blurred) {
      weaknesses.push(
        `Agency blurred or absent in ${blurred} of ` +
          `${prose.length} prose segments: who did what is ` +
          'unclear there. Ordinary, trauma-consistent, and ' +
          'strategic-consistent explanations all remain open; ' +
          'see both sides.',
      );
    }
  } else if (!agencyApplies) {
    notAssessed.push(
      'Agency omission: not assessed \u2014 directive genre, where ' +
        'the omitted actor is the convention of the form.',
    );
  }
  const directiveFamily =
    GENRE_FAMILIES[genre.primary] === 'directive';
  const hedged = prose.filter((s) =>
    values(s, 'modality').includes('possible'),
  ).length;
  const certain = prose.filter((s) =>
    values(s, 'modality').includes('certain'),
  ).length;
  if (hedged) {
    strengths.push(
      `Possibility markers present in ${hedged} segment(s): ` +
        'claims are hedged rather than stated as certain. ' +
        'Whether the hedge is calibrated is not assessed.',
    );
  }
  if (certain && !directiveFamily) {
    weaknesses.push(
      `Certainty markers in ${certain} segment(s): check ` +
        'whether certainty tracks checkable detail or outruns it.',
    );
  }
  const fragmented = prose.filter((s) => {
    const n = String(s.text ?? '').split(/\s+/).filter(Boolean).length;
    return n > 0 && n <= 5;
  }).length;
  if (fragmented && !directiveFamily) {
    weaknesses.push(
      `${fragmented} short fragmented segment(s): connective ` +
        'detail a reader needs may be missing. Exhaustion, ' +
        'medium, and second language are ordinary causes.',
    );
  }
  if (!strengths.length) {
    strengths.push(
      'No pattern strengths observed in this sample under the ' +
        'readings that apply to its genre.',
    );
  }
  if (!weaknesses.length) {
    weaknesses.push(
      'No pattern weaknesses observed in this sample under the ' +
        'readings that apply to its genre.',
    );
  }
  return {
    note: PROFILE_NOTE,
    genre: genre.primary ?? null,
    genre_family: GENRE_FAMILIES[genre.primary] ?? null,
    strengths,
    weaknesses,
    not_assessed: notAssessed,
    stylometry_layer: stylometryLayer(prose, directiveFamily),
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
    document_genre: genreOf(ingested),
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
    writing_profile: writingProfile(ingested),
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
  const lines = [`Record ${screenshotId}`, ''];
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
  const genre = explanation.document_genre;
  if (genre) {
    lines.push('Document genre (layer 0):');
    const scores = genre.scores || [];
    const primary = genre.primary;
    const found = scores.find((entry) => entry.genre === primary);
    const primaryScore = found ? found.score : 0;
    lines.push(
      `  Primary: ${primary} (${primaryScore.toFixed(2)}), ` +
        `confidence ${genre.confidence}; ` +
        `mixed: ${genre.mixed ? 'yes' : 'no'}.`,
    );
    if (scores.length) {
      lines.push(
        '  Scores, highest first: ' +
          scores
            .map(
              (entry) =>
                `${entry.genre} ${entry.score.toFixed(2)}` +
                (entry.genre === primary ? ' (primary)' : ''),
            )
            .join('; ') +
          '.',
      );
    }
    const signals = genre.signals || {};
    lines.push(
      '  Surface signals: ' +
        `${signals.lines || 0} lines, ` +
        `${signals.bullet_lines || 0} bullet lines, ` +
        `${signals.heading_lines || 0} heading lines, ` +
        `${signals.imperative_lines || 0} directive lines, ` +
        `${signals.question_lines || 0} questions, ` +
        `${signals.word_tokens || 0} word tokens.`,
    );
    const gates = genre.gates || {};
    lines.push(
      '  Readings: source attribution ' +
        `${gates.source_provenance || 'applied'}; ` +
        `agency omission ${gates.agency_omission || 'applied'}; ` +
        `imperative action ${gates.imperative_action || 'applied'}.`,
    );
    for (const note of genre.notes || []) lines.push(`  - ${note}`);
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
  const profile = explanation.writing_profile;
  if (profile) {
    lines.push('Writing-pattern profile (strengths and weaknesses):');
    lines.push(`  ${profile.note || PROFILE_NOTE}`);
    lines.push('  Strengths:');
    for (const item of profile.strengths || []) lines.push(`    - ${item}`);
    lines.push('  Weaknesses:');
    for (const item of profile.weaknesses || []) lines.push(`    - ${item}`);
    for (const item of profile.not_assessed || []) {
      lines.push(`  Not assessed: ${item}`);
    }
    const layer = profile.stylometry_layer || {};
    if (Object.keys(layer).length) {
      lines.push('  Stylometry layer (action verbs, pronouns):');
      const observed = layer.observed;
      if (observed) {
        const abs = observed.verb_abstraction_counts;
        const pyFloat = (v) =>
          v === null ? 'None' : Number.isInteger(v) ? `${v}.0` : `${v}`;
        lines.push(
          '    Observed: ' +
            `${observed.pronoun_total} pronouns ` +
            '(first-person singular share ' +
            `${pyFloat(observed.first_person_singular_share_of_pronouns)}, ` +
            'third-person share ' +
            `${pyFloat(observed.third_person_share_of_pronouns)}); ` +
            'third-person-action segments ' +
            `${observed.third_person_action_segments} of ` +
            `${observed.prose_segments}; verb abstraction ` +
            `{'descriptive_action': ${abs.descriptive_action}, ` +
            `'interpretive_action': ${abs.interpretive_action}, ` +
            `'state': ${abs.state}}.`,
        );
      }
      for (const item of layer.inferred || []) {
        lines.push(`    Inferred: ${item}`);
      }
      for (const item of layer.unknown || []) {
        lines.push(`    Unknown: ${item}`);
      }
    }
    lines.push('');
  }
  lines.push(explanation.limits || LIMITS);
  lines.push('');
  lines.push(explanation.guardrail || GUARDRAIL);
  return lines.join('\n') + '\n';
}
