// Disclosed usage-count cookie. Counts only, by design.
//
// What this module refuses to do, at design level rather than policy
// level: it never reads, stores, or transmits an IP address (there is
// no server and no network call in the page, so there is nothing to
// leak), never stores analyzed text, and never collects fingerprinting
// signals (no user agent, screen, timezone, canvas, or similar). The
// cookie value is aggregate counts only: scans run, exports copied,
// and a distribution over the engine's fixed genre labels. It carries
// no identifier at all -- not even the disclosed canary session tag,
// which lives only in the export the user chooses to share.
//
// Session cookie on purpose: no Max-Age/Expires, so counts live for
// the browser session and reset when it ends (browsers that restore
// sessions may restore the cookie too). Usage monitoring here means
// "how is this tool being used in this visit", visible to the user in
// the export; with no server, the counts are never aggregated
// remotely. First-party only, SameSite=Strict (the cookie is only
// read client-side, so nothing needs it sent on cross-site
// navigation), path-scoped to this page's directory, Secure on
// HTTPS. As with any cookie, the browser sends it back to this
// site's own host on a same-site reload, where the host may log it
// alongside the visitor address it necessarily sees to serve the
// page; the value it would send is the counts and nothing else, and
// the tool itself collects and aggregates nothing remotely.
//
// Every function fails open: if cookies are blocked or unavailable,
// the tool works identically and nothing nags.

export const USAGE_COOKIE_NAME = 'csl-usage-v1';

// The engine's fixed genre labels (worker/src/engine.js GENRE_TYPES).
// Allowlisted so an unexpected value can never smuggle text into the
// cookie: anything not on this list counts as 'unclassified'.
const GENRES = [
  'narrative',
  'testimony',
  'policy',
  'procedure',
  'instruction',
  'argument',
  'research',
  'reflection',
  'unclassified',
];

const MAX_COUNT = 1000000;

const cleanCount = (value) => {
  const n = Math.floor(Number(value));
  if (!Number.isFinite(n) || n < 0) return 0;
  return Math.min(n, MAX_COUNT);
};

export const emptyUsage = () => ({ v: 1, scans: 0, copies: 0, genres: {} });

// Parse a document.cookie string into sanitized counts, or null when
// our cookie is absent or unreadable. Unknown keys are dropped, so a
// tampered or foreign value cannot inject fields.
export const parseUsageCookie = (cookieString) => {
  if (typeof cookieString !== 'string') return null;
  for (const part of cookieString.split(';')) {
    const eq = part.indexOf('=');
    if (eq === -1) continue;
    if (part.slice(0, eq).trim() !== USAGE_COOKIE_NAME) continue;
    try {
      const parsed = JSON.parse(
        decodeURIComponent(part.slice(eq + 1).trim()),
      );
      if (!parsed || typeof parsed !== 'object') return null;
      const usage = emptyUsage();
      usage.scans = cleanCount(parsed.scans);
      usage.copies = cleanCount(parsed.copies);
      const genres =
        parsed.genres && typeof parsed.genres === 'object'
          ? parsed.genres
          : {};
      for (const genre of GENRES) {
        const count = cleanCount(genres[genre]);
        if (count > 0) usage.genres[genre] = count;
      }
      return usage;
    } catch {
      return null;
    }
  }
  return null;
};

export const serializeUsage = (usage) =>
  encodeURIComponent(
    JSON.stringify({
      v: 1,
      scans: cleanCount(usage && usage.scans),
      copies: cleanCount(usage && usage.copies),
      genres: Object.fromEntries(
        GENRES.filter(
          (genre) => cleanCount(usage && usage.genres && usage.genres[genre]) > 0,
        ).map((genre) => [genre, cleanCount(usage.genres[genre])]),
      ),
    }),
  );

// Path-scope to the page's directory (e.g. /cognitive-stylometry-lab/
// on GitHub Pages) so the cookie is not sent to sibling sites on the
// same host. Session cookie: deliberately no Max-Age/Expires.
export const usageCookieAttributes = (loc) => {
  const pathname =
    loc && typeof loc.pathname === 'string' ? loc.pathname : '/';
  const rawDir = pathname.endsWith('/')
    ? pathname
    : pathname.slice(0, pathname.lastIndexOf('/') + 1) || '/';
  // Strip ';' and whitespace so a crafted path cannot inject extra
  // cookie attributes.
  const dir = rawDir.replace(/[;\s]/g, '') || '/';
  const secure = loc && loc.protocol === 'https:' ? '; Secure' : '';
  return `; Path=${dir}; SameSite=Strict${secure}`;
};

export const readUsage = (doc) => {
  try {
    return parseUsageCookie(doc.cookie);
  } catch {
    return null;
  }
};

// Write counts and verify by reading back: document.cookie fails
// silently when cookies are blocked, so the read-back is the only
// honest success signal. Returns the stored counts, or null when the
// cookie could not be stored (blocked/unavailable: fail open).
export const writeUsage = (doc, usage, loc) => {
  try {
    doc.cookie =
      `${USAGE_COOKIE_NAME}=${serializeUsage(usage)}` +
      usageCookieAttributes(loc);
  } catch {
    return null;
  }
  const stored = readUsage(doc);
  // Full serialized equality, not just scans: if writes are blocked
  // while an older cookie exists, the stale value must not pass as a
  // successful write (e.g. recordCopy changing only copies).
  if (!stored || serializeUsage(stored) !== serializeUsage(usage)) {
    return null;
  }
  return stored;
};

export const recordScan = (doc, genre, loc) => {
  const usage = readUsage(doc) || emptyUsage();
  usage.scans = cleanCount(usage.scans + 1);
  const label = GENRES.includes(genre) ? genre : 'unclassified';
  usage.genres[label] = cleanCount((usage.genres[label] || 0) + 1);
  return writeUsage(doc, usage, loc);
};

export const recordCopy = (doc, loc) => {
  const usage = readUsage(doc) || emptyUsage();
  usage.copies = cleanCount(usage.copies + 1);
  return writeUsage(doc, usage, loc);
};

// Expire the cookie with the same path it was set with, then verify
// it is actually gone. Returns true when no usage cookie remains.
export const clearUsage = (doc, loc) => {
  try {
    doc.cookie =
      `${USAGE_COOKIE_NAME}=; Max-Age=0` + usageCookieAttributes(loc);
  } catch {
    return false;
  }
  return readUsage(doc) === null;
};

export const formatUsage = (usage) => {
  if (!usage) return null;
  const genres = GENRES.filter((genre) => usage.genres[genre] > 0)
    .map((genre) => `${genre} ${usage.genres[genre]}`)
    .join(', ');
  return (
    `Usage counts (disclosed session cookie, counts only, no IP ` +
    `address, no text, no identifier): ${usage.scans} scan(s), ` +
    `${usage.copies} export copy action(s) this browser session` +
    (genres ? `; genres: ${genres}` : '') +
    '. Clearable on the page with the local profile.'
  );
};
