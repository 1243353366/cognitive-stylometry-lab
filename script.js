const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');
const analyzeBtn = document.getElementById('analyzeBtn');
const status = document.querySelector('.status');

// Scroll buttons: elements with data-scroll-target="<id>" scroll to that
// section. Guarded so a missing target is a no-op instead of a crash.
const scrollButtons = document.querySelectorAll('[data-scroll-target]');

scrollButtons.forEach((button) => {
  button.addEventListener('click', () => {
    const targetId = button.getAttribute('data-scroll-target');
    const target = targetId ? document.getElementById(targetId) : null;
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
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

if (fileInput && status) {
  fileInput.addEventListener('change', (event) => {
    const files = event.target.files;
    renderFiles(files);
    status.textContent = files && files.length > 0 ? `${files.length} files queued` : 'Ready';
  });
}

if (analyzeBtn && fileInput && status) {
  analyzeBtn.addEventListener('click', () => {
    if (!fileInput.files || fileInput.files.length === 0) {
      status.textContent = 'Select files first';
      return;
    }

    // Demo only: no file is uploaded, read, or analysed. The timer
    // simulates the demo flow, and every state during it says so.
    status.textContent = 'Demo running — no files are read or analysed';
    analyzeBtn.textContent = 'Demo running…';
    analyzeBtn.disabled = true;

    setTimeout(() => {
      status.textContent = 'Demo complete — no analysis ran';
      analyzeBtn.textContent = 'Run demo';
      analyzeBtn.disabled = false;
    }, 1200);
  });
}
