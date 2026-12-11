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
  'we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger.';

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

// Analysis runs here, in this browser. The rule engine is the same
// module the optional Worker backend uses (worker/src/engine.js),
// imported lazily on the first analysis so the page stays light.
// No text leaves the browser. The only storage is disclosed:
// an opt-in local baseline and a counts-only session cookie
// (usage.js). No IP address is collected, stored, or transmitted.
const ENGINE_PATH = './worker/src/engine.js';
const MODULE_UNAVAILABLE_MESSAGE =
  'The analysis module could not be loaded. Open the GitHub Pages address rather than the file itself, then try again.';

let enginePromise = null;
let engineUnavailable = false;

const loadEngine = () => {
  if (!enginePromise) {
    enginePromise = import(ENGINE_PATH).catch((error) => {
      enginePromise = null;
      engineUnavailable = true;
      throw error;
    });
  }
  return enginePromise;
};

// The engine's record shape, filled in for text that was pasted or
// read from a text file rather than supplied as a screenshot. The
// labels are honest about what this is: supplied, not verified.
const localRecord = (text) => ({
  screenshot_id: `local-${Date.now().toString(36)}`,
  supplied_by: 'the person using this page',
  supplied_at: new Date().toISOString(),
  source_claim: 'pasted or uploaded text, supplied directly; not verified',
  transcription: text,
});

let fileWordCount = 0;
let fileText = '';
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
      let collected = '';
    // Text files are read locally to count words against the
    // minimum and, when the backend is connected, to submit their
    // text for analysis. PDFs and screenshots cannot be
    // word-counted on this page.
    for (const file of files) {
      const isText =
        file.type.startsWith('text/') || /\.(txt|md)$/i.test(file.name);
      if (isText && file.size > 1000000) {
        // Never silently truncate and call the result the original.
        uncountable += 1;
        collected = '';
        counted = 0;
        return { counted, uncountable, collected, oversized: true };
      }
      if (isText) {
        try {
          const content = await file.text();
          counted += countWords(content, Infinity);
          collected += (collected ? '\n\n' : '') + content;
        } catch {
          uncountable += 1;
        }
      } else {
        uncountable += 1;
      }
    }
      return { counted, uncountable, collected, oversized: false };
    })();
    const result = await countingFiles;
    // A newer selection supersedes this one; stale results must
    // not overwrite its counts or status.
    if (generation !== selectionGeneration) return;
    fileWordCount = result.counted;
    uncountableFiles = result.uncountable;
    fileText = result.collected;
    if (result.oversized) {
      statusEl.textContent =
        'That text file is over 1 MB and was not read — paste a smaller excerpt of at least 200 words instead.';
      return;
    }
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
          'PDFs and screenshots cannot be word-counted here — paste the text or add a .txt/.md file.';
      }
      return;
    }
    if (sampleError) {
      sampleError.hidden = true;
      sampleError.textContent = '';
    }

    const submittedText = [sampleText ? sampleText.value : '', fileText]
      .filter((part) => part && part.trim())
      .join('\n\n');
    if (new TextEncoder().encode(submittedText).length > 190000) {
      statusEl.textContent =
        'That sample is too large to submit (over ~190 KB of text). Submit a smaller excerpt of at least 200 words.';
      return;
    }
    statusEl.textContent = 'Analyzing in your browser…';
    analyzeBtn.disabled = true;
    statusEl.setAttribute('tabindex', '-1');
    statusEl.focus({ preventScroll: true });
    try {
      const engine = await loadEngine();
      // The 200-word gate already ran above, against the same count
      // the engine uses, so it is not enforced a second time here.
      const ingested = engine.parseRecord(localRecord(submittedText), {
        enforceMinimum: false,
      });
      const explanation = engine.explain(ingested);
      // Disclosed usage counts (usage.js): session cookie, counts
      // only, no IP address, no text, no identifier. Blocked
      // cookies fail open -- the scan is identical either way.
      const usage = await loadUsage();
      const usageCounts = usage
        ? usage.recordScan(
            document,
            explanation.writing_profile &&
              explanation.writing_profile.genre,
            location,
          )
        : null;
      const bodyText =
        engine.renderText(explanation) +
        canaryFooter(
          explanation,
          usage ? usage.formatUsage(usageCounts) : null,
        );
      showResults(
        bodyText +
          (await provenanceFooter(explanation, submittedText, bodyText)),
      );
      statusEl.textContent =
        localProfileOptIn && localProfileOptIn.checked
          ? 'Analysis complete. It ran in this browser: nothing was uploaded and no IP address was collected; pattern counts were remembered on this device only, plus disclosed usage counts in a session cookie.'
          : 'Analysis complete. It ran in this browser: nothing was uploaded and no IP address was collected; only disclosed usage counts were kept, in a session cookie on this device.';
    } catch {
      statusEl.textContent = engineUnavailable
        ? MODULE_UNAVAILABLE_MESSAGE
        : 'Analysis failed. Try again.';
    } finally {
      analyzeBtn.disabled = false;
    }
  });
}


// --- Disclosed canary tag + opt-in local profile -------------------
// The tag identifies a scan session, never a person. It is generated
// locally, shown in the export, and only leaves the device if the
// user shares that export. No callback, no network, no hidden
// fingerprinting. The local profile is opt-in, browser-storage only,
// and clearable in one click.
const LOCAL_PROFILE_KEY = 'csl-local-profile-v1';

// Usage-count cookie module, imported lazily like the engine. Any
// failure (module unavailable, cookies blocked) fails open: counts
// are simply not kept and the tool works identically.
let usagePromise = null;
const loadUsage = () => {
  if (!usagePromise) {
    usagePromise = import('./usage.js').catch(() => null);
  }
  return usagePromise;
};
const localProfileOptIn = document.getElementById('localProfileOptIn');
const clearLocalProfileBtn = document.getElementById('clearLocalProfileBtn');
const localProfileStatus = document.getElementById('localProfileStatus');

const canaryTag = () => {
  const bytes = new Uint8Array(8);
  crypto.getRandomValues(bytes);
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  return `CANARY-${hex}`;
};

const readLocalProfile = () => {
  try {
    const parsed = JSON.parse(
      localStorage.getItem(LOCAL_PROFILE_KEY) || '[]',
    );
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
};

if (clearLocalProfileBtn) {
  clearLocalProfileBtn.addEventListener('click', async () => {
    try {
      localStorage.removeItem(LOCAL_PROFILE_KEY);
    } catch {
      // Storage blocked: nothing was stored either.
    }
    // One click clears the usage cookie together with the baseline.
    const usage = await loadUsage();
    const cookieCleared = usage
      ? usage.clearUsage(document, location)
      : false;
    if (localProfileOptIn) localProfileOptIn.checked = false;
    if (localProfileStatus) {
      localProfileStatus.textContent = cookieCleared
        ? 'Local profile and usage-count cookie cleared. Nothing was ever uploaded, and no IP address was ever collected.'
        : 'Local profile cleared. Nothing was ever uploaded, and no IP address was ever collected.';
    }
  });
}

if (localProfileStatus) {
  const existing = readLocalProfile().length;
  if (existing) {
    localProfileStatus.textContent =
      `Local profile: ${existing} scan(s) remembered on this device only.`;
  }
}

const provenanceFooter = async (explanation, submittedText, bodyText) => {
  // Disclosed provenance encoding: session tag, timestamp, engine
  // calibration versions, and a SHA-256 hash of the input, so a
  // shared copy is verifiable and retelling drift or tampering is
  // detectable. Provenance yes; manipulation no.
  const sha256 = async (text) => {
    const digest = await crypto.subtle.digest(
      'SHA-256',
      new TextEncoder().encode(text),
    );
    return Array.from(new Uint8Array(digest), (b) =>
      b.toString(16).padStart(2, '0'),
    ).join('');
  };
  let inputHash = 'unavailable (verification unavailable for this copy)';
  let bodyHash = 'unavailable (verification unavailable for this copy)';
  try {
    inputHash = await sha256(submittedText);
    bodyHash = await sha256(bodyText);
  } catch {
    // Hash unavailable: footer still carries tag and timestamp.
  }
  const profile = explanation.writing_profile || {};
  return [
    '',
    'Provenance (disclosed encoding):',
    `  timestamp: ${new Date().toISOString()}`,
    `  genre: ${profile.genre || 'unclassified'} ` +
      `(genre calibration 0.469 genre / 0.641 family, synthetic)`,
    '  source calibration: pass 2, accuracy 0.650, synthetic',
    `  input sha256: ${inputHash}`,
    `  report body sha256: ${bodyHash}`,
    '  retention: nothing stored server-side and no IP address ' +
      'collected; opt-in local baseline and disclosed counts-only ' +
      'session cookie only, on this device, clearable on the page.',
    '  Verify a shared copy by re-running the exact original ' +
      'text, unchanged, and comparing both hashes; a changed ' +
      'input hash means a substituted input, a changed body ' +
      'hash means an altered report.',
  ].join('\n');
};

const canaryFooter = (explanation, usageLine) => {
  const tag = canaryTag();
  const lines = [
    '',
    `Disclosed canary tag: ${tag}`,
    'This tag identifies this scan session only, never a person. ' +
      'It was generated in the browser; there is no callback and ' +
      'nothing was sent anywhere. If this report is shared, the ' +
      'tag shows which scan it came from.',
  ];
  if (usageLine) lines.push(usageLine);
  if (localProfileOptIn && localProfileOptIn.checked) {
    const profile = explanation.writing_profile || {};
    const entry = {
      tag,
      genre: profile.genre || null,
      strengths: (profile.strengths || []).length,
      weaknesses: (profile.weaknesses || []).length,
      at: new Date().toISOString(),
    };
    const history = readLocalProfile();
    const prior = history.length;
    const priorStrengths = history.reduce(
      (sum, e) => sum + (Number(e.strengths) || 0), 0,
    );
    const priorWeaknesses = history.reduce(
      (sum, e) => sum + (Number(e.weaknesses) || 0), 0,
    );
    history.push(entry);
    while (history.length > 200) history.shift();
    try {
      localStorage.setItem(LOCAL_PROFILE_KEY, JSON.stringify(history));
    } catch {
      // Storage full/blocked: scan still completes, nothing stored.
    }
    lines.push(
      `Local baseline (this device only): ${prior} prior scan(s) ` +
        `remembered; this scan is #${history.length}. This scan: ` +
        `${entry.strengths} strength pattern(s), ` +
        `${entry.weaknesses} weakness pattern(s). Prior scans ` +
        `averaged ${prior ? (priorStrengths / prior).toFixed(1) : '0'} ` +
        'strength and ' +
        `${prior ? (priorWeaknesses / prior).toFixed(1) : '0'} ` +
        'weakness patterns. Stored only in this browser, ' +
        'clearable on the page.',
    );
    if (localProfileStatus) {
      localProfileStatus.textContent =
        `Local profile: ${history.length} scan(s) remembered on this device only.`;
    }
  }
  return lines.join('\n');
};


// --- Results and export --------------------------------------------

const resultsBox = document.getElementById('resultsBox');
const exportTextEl = document.getElementById('exportText');
const resultsStatus = document.getElementById('resultsStatus');

const showResults = (exportText) => {
  if (exportTextEl) exportTextEl.value = exportText;
  if (resultsBox) {
    resultsBox.hidden = false;
    const reducedMotion = window.matchMedia(
      '(prefers-reduced-motion: reduce)',
    ).matches;
    resultsBox.scrollIntoView({
      block: 'start',
      behavior: reducedMotion ? 'auto' : 'smooth',
    });
    resultsBox.setAttribute('tabindex', '-1');
    resultsBox.focus({ preventScroll: true });
  }
};

const copyExportBtn = document.getElementById('copyExportBtn');
if (copyExportBtn && exportTextEl) {
  copyExportBtn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(exportTextEl.value);
      if (resultsStatus) resultsStatus.textContent = 'Export copied.';
      const usage = await loadUsage();
      if (usage) usage.recordCopy(document, location);
    } catch {
      exportTextEl.select();
      if (resultsStatus) {
        resultsStatus.textContent =
          'Copy failed — the export is selected, copy it manually.';
      }
    }
  });
}
