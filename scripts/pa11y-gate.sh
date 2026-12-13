#!/bin/sh
# Optional dev-only secondary accessibility check: Pa11y + HTML CodeSniffer.
# Different engine from axe-core; that independence is the boost.
# NOT wired into CI/pre-commit: a manual gate you run; it stops at the
# first failing target and exits non-zero loudly. No retries, no
# silent pass, no WAVE API. Not a permanent dependency, but npx does
# download pa11y@10.0.0 (top package pinned; transitive deps unpinned,
# no lockfile) into ~/.npm/_npx and Puppeteer Chrome into
# ~/.cache/puppeteer on first run -- that supply-chain surface is why
# this stays optional/manual, not a pipeline dependency.
# scripts/pa11y-config.json passes --no-sandbox (required as
# root/in containers, applied unconditionally). Therefore this script
# REJECTS remote URLs: local/trusted files only.
# Warnings/notices are INCLUDED in output (contrast "cannot
# determine" abstentions must be visible, never a clean-looking PASS);
# only errors fail the gate (--level error --threshold 0).
# Exit codes: 0 pass (errors=0; warnings/notices shown above),
# 1 accessibility errors found, 2 npx missing, 3 tool failure
# (crash/timeout/missing file/remote target rejected).
# Usage: scripts/pa11y-gate.sh [local-file ...]
# Default target: index.html
# Canonical copy: keep in sync with the sibling repo's
# scripts/pa11y-gate.sh (only the default target differs).
set -u
if ! command -v npx >/dev/null 2>&1; then
  echo "pa11y-gate: FAIL LOUDLY: npx not found; install Node.js or bypass manually" >&2
  exit 2
fi
repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
# Resolve user targets against the CALLER's cwd before changing dir,
# so a relative path can never silently check a different file.
if [ "$#" -eq 0 ]; then
  set -- "$repo_dir/index.html"
fi
for target in "$@"; do
  case "$target" in
    http://*|https://*)
      echo "pa11y-gate: FAIL LOUDLY: remote target rejected (no-sandbox config, local/trusted only): $target" >&2
      exit 3 ;;
    file://*) arg=${target#file://} ;;
    /*) arg="$target" ;;
    *) arg="$(pwd)/$target" ;;
  esac
  if [ ! -f "$arg" ]; then
    echo "pa11y-gate: FAIL LOUDLY: file not found: $arg" >&2
    exit 3
  fi
  echo "pa11y-gate: $arg (htmlcs, WCAG2AA, errors fail, warnings/notices shown)"
  npx --yes pa11y@10.0.0 --config "$repo_dir/scripts/pa11y-config.json" \
    --runner htmlcs --standard WCAG2AA --threshold 0 --level error \
    --include-warnings --include-notices --timeout 60000 "$arg"
  code=$?
  if [ "$code" -eq 2 ]; then
    echo "pa11y-gate: FAIL: accessibility errors in $arg" >&2
    exit 1
  elif [ "$code" -ne 0 ]; then
    echo "pa11y-gate: FAIL LOUDLY: tool failure (pa11y exit $code) on $arg" >&2
    exit 3
  fi
done
echo "pa11y-gate: PASS errors=0 (warnings/notices above are manual-check prompts and contrast abstentions, NOT contrast passes)"
