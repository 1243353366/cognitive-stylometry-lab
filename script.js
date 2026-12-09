const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');
const analyzeBtn = document.getElementById('analyzeBtn');
const statusEl = document.querySelector('.status');
const sampleText = document.getElementById('sampleText');
const sampleCount = document.getElementById('sampleCount');
const sampleError = document.getElementById('sampleError');

// Minimum sample gate. The method is meant for more than a couple of
// sentences: under 200 words does not run. Word counting matches
// screenshot/ingest.py count_words: whitespace-separated tokens
// containing at least one letter or digit (hyphenated = one word,
// numbers count, punctuation-only tokens do not).
const MIN_SAMPLE_WORDS = 200;
const SAMPLE_TOO_SHORT_MESSAGE =
  'we need more context. Please provide a bigger sample.';

// Whitespace class matches Python str.split() exactly, so the page
// and the backend count the same sample the same way.
const countWords = (text, limit = MIN_SAMPLE_WORDS) => {
  let count = 0;
  for (const token of String(text || '').split(
    // eslint-disable-next-line no-control-regex -- Python whitespace parity
    /[\t\n\v\f\r \u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/,
  )) {
    if (/[\p{L}\p{N}]/u.test(token)) {
      count += 1;
      if (count >= limit) break;
    }
  }
  return count;
};

let fileWordCount = 0;
let uncountableFiles = 0;
let countingFiles = null;
let selectionGeneration = 0;

const totalWords = () =>
  countWords(sampleText ? sampleText.value : '', Infinity) + fileWordCount;

const updateSampleCount = () => {
  if (sampleCount) {
    sampleCount.textContent = `${totalWords()} / ${MIN_SAMPLE_WORDS} words`;
  }
  if (sampleError && !sampleError.hidden && totalWords() >= MIN_SAMPLE_WORDS) {
    const hadFocus = document.activeElement === sampleError;
    sampleError.hidden = true;
    sampleError.textContent = '';
    if (hadFocus && analyzeBtn) analyzeBtn.focus({ preventScroll: true });
  }
};

if (sampleText) {
  sampleText.addEventListener('input', updateSampleCount);
  updateSampleCount();
}

// The stacked profile, in the browser. Mirrors bridge/profile.py
// (LAYERS) and docs/stacked-profile.md — keep all three in sync.
// Each layer states what it contributes and what it cannot establish;
// the profile never produces a diagnosis or a verdict.
const PROFILE_LAYERS = [
  { id: 'conflict', name: 'Conflict spectrum', contributes: 'Conflict behavior: initiation, engagement, motivation, regulation, responsibility, termination', cannotEstablish: 'A fixed personality type' },
  { id: 'observing', name: 'Observing vs. inferring', contributes: 'Inference limits: observable behavior (high confidence) vs. tendencies (low–moderate) vs. diagnosis (very low from writing alone)', cannotEstablish: 'Intentions, private emotions, attachment, diagnosis, whether someone is consciously manipulating someone' },
  { id: 'attribution', name: 'Behavioral attribution', contributes: 'Authorship resemblance, thinking style, emotional/interpersonal signatures, cross-domain attribution (83.5% in-domain vs. 34.3% cross-domain)', cannotEstablish: 'Identity from similarity alone' },
  { id: 'translation', name: 'Post-translation authorship', contributes: 'What survives translation: conceptual framing, argument structure, information structure; what translation destroys; anonymization limits', cannotEstablish: 'That translation makes a text unattributable' },
  { id: 'forensic', name: 'Forensic behavioral analysis', contributes: 'Proposed: discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, confounds', cannotEstablish: 'Anything, until implemented and validated — it is a proposal' },
  { id: 'ai', name: 'AI detection vs. AI stylometry', contributes: 'Which model produced a passage (Q1) and what AI contributed regardless of model (Q2); Pangram baseline; feature extraction', cannotEstablish: 'A single percentage as a profile' },
  { id: 'ealf', name: 'Emotional forensics (EALF)', contributes: 'Observable emotional expression and change from baseline; possible activation with alternatives and confidence. Includes the neuropsychological and personality-pattern comparison layer (NPD, BPD, autism, ADHD) as a sub-layer of EALF, not a separate layer', cannotEstablish: 'Actual emotional state, trauma history, or psychological condition; a diagnosis of any condition' },
];

const renderProfileStack = () => {
  const list = document.getElementById('profileStack');
  if (!list) return;
  // textContent only, as with file names: layer text is ours, but
  // the same rule applies everywhere in this file.
  list.textContent = '';
  PROFILE_LAYERS.forEach((layer, index) => {
    const item = document.createElement('li');
    const title = document.createElement('strong');
    title.textContent = `${index + 1}. ${layer.name}`;
    const body = document.createElement('span');
    body.textContent = ` — ${layer.contributes}. Cannot establish: ${layer.cannotEstablish}.`;
    item.appendChild(title);
    item.appendChild(body);
    list.appendChild(item);
  });
};

renderProfileStack();

// Scroll buttons: elements with data-scroll-target="<id>" scroll to that
// section. Guarded so a missing target is a no-op instead of a crash.
const scrollButtons = document.querySelectorAll('[data-scroll-target]');

scrollButtons.forEach((button) => {
  button.addEventListener('click', () => {
    const targetId = button.getAttribute('data-scroll-target');
    const target = targetId ? document.getElementById(targetId) : null;
    if (target) {
      const reducedMotion = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches;
      target.scrollIntoView({
        behavior: reducedMotion ? 'auto' : 'smooth',
        block: 'start',
      });
    }
  });
});

const formatSize = (bytes) => {
  if (!Number.isFinite(bytes) || bytes < 0) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

const renderFiles = (files) => {
  if (!fileList) return;
  // Clear first, then build list items with textContent. File names come
  // from the user's filesystem and must never be inserted as HTML:
  // a crafted name such as "<img src=x onerror=...>" would otherwise
  // be parsed as markup.
  fileList.textContent = '';
  if (!files || files.length === 0) {
    const item = document.createElement('li');
    item.textContent = 'No files selected';
    fileList.appendChild(item);
    return;
  }

  Array.from(files).forEach((file) => {
    const item = document.createElement('li');
    const size = formatSize(file.size);
    item.textContent = size ? `${file.name} (${size})` : file.name;
    fileList.appendChild(item);
  });
};

if (fileInput && statusEl) {
  fileInput.addEventListener('change', async (event) => {
    const files = Array.from(event.target.files || []);
    const generation = ++selectionGeneration;
    renderFiles(files);
    fileWordCount = 0;
    uncountableFiles = 0;
    // Run demo awaits this, so a click during counting cannot read
    // a stale partial total.
    countingFiles = (async () => {
      let counted = 0;
      let uncountable = 0;
    // Text files are read locally, only to count words against the
    // minimum. Nothing is uploaded or analysed in this demo. PDFs
    // and screenshots cannot be word-counted on this page.
    for (const file of files) {
      const isText =
        file.type.startsWith('text/') || /\.(txt|md)$/i.test(file.name);
      if (isText) {
        try {
          // Read at most the first megabyte: far more than 200
          // words, and a huge file cannot hang the tab.
          counted += countWords(await file.slice(0, 1000000).text());
        } catch {
          uncountable += 1;
        }
      } else {
        uncountable += 1;
      }
    }
      return { counted, uncountable };
    })();
    const result = await countingFiles;
    // A newer selection supersedes this one; stale results must
    // not overwrite its counts or status.
    if (generation !== selectionGeneration) return;
    fileWordCount = result.counted;
    uncountableFiles = result.uncountable;
    updateSampleCount();
    statusEl.textContent =
      files.length > 0
        ? `${files.length} file${files.length === 1 ? '' : 's'} queued`
        : 'Ready';
  });
}

if (analyzeBtn && statusEl) {
  analyzeBtn.addEventListener('click', async () => {
    if (countingFiles) await countingFiles;
    if (totalWords() < MIN_SAMPLE_WORDS) {
      if (sampleError) {
        sampleError.textContent = SAMPLE_TOO_SHORT_MESSAGE;
        sampleError.hidden = false;
        sampleError.focus({ preventScroll: true });
      }
      // The alert + focus move announce the error; the status line
      // only adds the uncountable-file explanation, never a repeat.
      if (uncountableFiles > 0) {
        statusEl.textContent =
          'PDFs and screenshots cannot be word-counted in this demo — paste the text or add a .txt/.md file.';
      }
      return;
    }
    if (sampleError) {
      sampleError.hidden = true;
      sampleError.textContent = '';
    }

    // Demo only: nothing is uploaded or analysed; typed text and
    // text files were counted locally for the minimum. The timer
    // simulates the demo flow, and every state during it says so.
    statusEl.textContent = 'Demo running — nothing is uploaded or analysed';
    analyzeBtn.textContent = 'Demo running…';
    analyzeBtn.disabled = true;
    // Disabling the focused button drops keyboard focus to <body>;
    // move it to the status so tab order resumes from here.
    statusEl.setAttribute('tabindex', '-1');
    statusEl.focus({ preventScroll: true });

    setTimeout(() => {
      statusEl.textContent = 'Demo complete — no analysis ran';
      analyzeBtn.textContent = 'Run demo';
      analyzeBtn.disabled = false;
    }, 1200);
  });
}
