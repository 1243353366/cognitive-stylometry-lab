const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');
const analyzeBtn = document.getElementById('analyzeBtn');
const statusEl = document.querySelector('.status');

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
  fileInput.addEventListener('change', (event) => {
    const files = event.target.files;
    renderFiles(files);
    statusEl.textContent =
      files && files.length > 0
        ? `${files.length} file${files.length === 1 ? '' : 's'} queued`
        : 'Ready';
  });
}

if (analyzeBtn && fileInput && statusEl) {
  analyzeBtn.addEventListener('click', () => {
    if (!fileInput.files || fileInput.files.length === 0) {
      statusEl.textContent = 'Select files first';
      return;
    }

    // Demo only: no file is uploaded, read, or analysed. The timer
    // simulates the demo flow, and every state during it says so.
    statusEl.textContent = 'Demo running — no files are read or analysed';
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
