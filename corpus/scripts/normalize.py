"""Text normalization for the allegation-linguistics corpus.

Never overwrites the original text. Normalization produces a
separate processed copy and records every change it made, so the
original and the transformation are both recoverable.

Standard library only.
"""

import re
import unicodedata

_WS_RUN = re.compile(r"[ \t\r\f\v]+")


def normalize(text):
    """Return (normalized_text, changes).

    Changes is a list of human-readable descriptions of what was
    changed, so the transformation is auditable. The original text
    is never modified in place; callers keep it in data/raw/.
    """
    changes = []
    out = text

    nfc = unicodedata.normalize("NFC", out)
    if nfc != out:
        changes.append("unicode normalized to NFC")
        out = nfc

    stripped = out.strip()
    if stripped != out:
        changes.append("leading/trailing whitespace stripped")
        out = stripped

    collapsed = _WS_RUN.sub(" ", out)
    if collapsed != out:
        changes.append("runs of whitespace collapsed to a single space")
        out = collapsed

    # Trailing spaces left before a newline by the collapse above.
    trimmed_lines = re.sub(r" +\n", "\n", out)
    if trimmed_lines != out:
        changes.append("trailing spaces before line breaks removed")
        out = trimmed_lines

    # Normalize line endings to \n, keeping paragraph breaks.
    unified = out.replace("\r\n", "\n").replace("\r", "\n")
    if unified != out:
        changes.append("line endings unified to \\n")
        out = unified

    return out, changes


def split_segments(text):
    """Split normalized text into sentence-ish segments.

    Deliberately simple: splits on sentence-ending punctuation
    followed by whitespace, and on blank lines (paragraph breaks).
    Segment boundaries are recorded, not assumed to be meaningful.
    """
    segments = []
    for paragraph in text.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        parts = re.split(r"(?<=[.!?])\s+", paragraph)
        for part in parts:
            part = part.strip()
            if part:
                segments.append(part)
    return segments
