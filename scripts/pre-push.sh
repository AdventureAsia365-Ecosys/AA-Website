#!/usr/bin/env bash
# AA-Website pre-push checks (AA-1271): the commands of .github/workflows/ci.yml and secret-scan.yml, run locally
# before a push so a red CI run is caught here. Every command below is copied from those workflows: when a workflow
# step changes, change it here too (tests/test_prepush.py checks the commands still match).
#
# Usage (from anywhere inside the repo):
#   scripts/pre-push.sh          fast mode (default): unit tests, build + site rules + html-validate, lean guard,
#                                gitleaks on the pushed commits
#   scripts/pre-push.sh --full   fast mode plus the headless browser check and the accessibility gate (ci.yml job
#                                `browser`; needs `npx playwright install chromium` once). Also: AA_PREPUSH=full
#   scripts/pre-push.sh --plan   print the checks the chosen mode runs and exit (nothing runs)
#   --hook                       set by .githooks/pre-push: reads git's pre-push lines from stdin
# Environment: AA_PREPUSH_BASE=<ref> (default origin/main) for the lean guard and gitleaks range;
#   AA_GITLEAKS=<path> a gitleaks binary (default: `gitleaks` on PATH); AA_SKIP_GITLEAKS=1 skips the scan with a
#   warning (CI's Secret Scan still runs it).
# Missing packages (no node_modules: run `npm ci`): the build, site rules and html-validate are skipped with a note in
# fast mode and fail in full mode. A missing gitleaks binary is a note: CI's Secret Scan is the gate.
# Install: scripts/install-hooks.sh. Bypass once: git push --no-verify. Remove: git config --unset core.hooksPath.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "pre-push: not inside a git repo" >&2; exit 2; }
cd "$ROOT" || exit 2
# S272: never inherit git's repo-local variables (GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE, ...).
unset $(git rev-parse --local-env-vars)

MODE=fast
HOOK=0
PLAN=0
[ "${AA_PREPUSH:-}" = "full" ] && MODE=full
while [ $# -gt 0 ]; do
  case "$1" in
    --full) MODE=full ;;
    --plan) PLAN=1 ;;
    --hook) HOOK=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) [ "$HOOK" = 1 ] || { echo "pre-push: unknown option $1 (see --help)" >&2; exit 2; } ;;  # git: <remote> <url>
  esac
  shift
done

BASE="${AA_PREPUSH_BASE:-origin/main}"
CHECKS=(unit site html-validate lean gitleaks)
[ "$MODE" = full ] && CHECKS+=(browser axe)

if [ "$PLAN" = 1 ]; then
  echo "mode $MODE, base $BASE"
  for c in "${CHECKS[@]}"; do echo "check $c"; done
  exit 0
fi

if [ "$HOOK" = 1 ]; then
  head="$(git rev-parse HEAD 2>/dev/null)" || head=""
  pushed=0
  other=""
  while read -r local_ref local_sha _remote_ref _remote_sha; do
    [[ "$local_sha" =~ ^0+$ ]] && continue          # branch deletion: nothing to check
    pushed=1
    commit="$(git rev-parse -q --verify "$local_sha^{commit}" 2>/dev/null)" || commit="$local_sha"
    [[ "$commit" == "$head" ]] || other="$local_ref ($local_sha)"
  done
  if [[ -n "$other" ]]; then
    echo "pre-push: the checks run on HEAD (${head:-none}), not the pushed $other; check out that branch and push again" >&2
    exit 1
  fi
  [[ $pushed -eq 0 || -z "$head" ]] && exit 0
fi

FAILED=()
NOTES=()
run() {  # run <check id> <command...>
  local id="$1"; shift
  echo "== $id: $*"
  if "$@"; then echo "   ok"; else FAILED+=("$id"); echo "   FAILED: $id" >&2; fi
}
note() { NOTES+=("$1"); echo "   note: $1"; }

has_packages() { [ -d node_modules/@fontsource ] && [ -x node_modules/.bin/html-validate ]; }
DIST="$(mktemp -d "${TMPDIR:-/tmp}/aa-website-prepush.XXXXXX")"
trap 'rm -rf "$DIST"' EXIT

for c in "${CHECKS[@]}"; do
  case "$c" in
    unit)
      run unit python3 -B -m unittest discover -s tests ;;
    site)
      if has_packages; then
        run build python3 -B tools/build.py --out "$DIST/dist"
        run site-rules python3 -B tools/check_site.py "$DIST/dist"
      elif [ "$MODE" = full ]; then
        FAILED+=("site"); echo "   FAILED: site (no node_modules: run npm ci)" >&2
      else
        note "build and site rules skipped: no node_modules (run npm ci); CI runs them"
      fi ;;
    html-validate)
      if has_packages && [ -d "$DIST/dist" ]; then
        run html-validate npx --no-install html-validate "$DIST/dist/**/*.html"
      elif [ "$MODE" = full ]; then
        FAILED+=("html-validate"); echo "   FAILED: html-validate (no build)" >&2
      else
        note "html-validate skipped: no build"
      fi ;;
    lean)
      run lean python3 -I -B tools/repo/lean_guard.py --base "$BASE" --head HEAD --allow-missing-base ;;
    gitleaks)
      if [ "${AA_SKIP_GITLEAKS:-}" = 1 ]; then
        note "gitleaks skipped (AA_SKIP_GITLEAKS=1); CI Secret Scan still runs it"
        continue
      fi
      bin="${AA_GITLEAKS:-$(command -v gitleaks || true)}"
      if [ -z "$bin" ] || ! "$bin" version >/dev/null 2>&1; then
        note "gitleaks not found or not working (set AA_GITLEAKS); CI Secret Scan runs it"
        continue
      fi
      if ! git rev-parse -q --verify "$BASE^{commit}" >/dev/null; then
        note "gitleaks skipped: base $BASE not found (git fetch origin)"
        continue
      fi
      run gitleaks "$bin" git --log-opts="$BASE..HEAD" --config .gitleaks.toml --redact --no-banner ;;
    browser)
      # tests/browser/serve.mjs serves ./dist: build it here, else a missing or old dist is what gets checked.
      run browser-build python3 -B tools/build.py
      run browser npx --no-install playwright test ;;
    axe)
      run axe node tools/kit/axe-gate.mjs check --baseline tests/browser/axe-baseline.json --results test-results/a11y --strict ;;
  esac
done

echo
echo "pre-push ($MODE): ${#CHECKS[@]} checks, ${#FAILED[@]} failed, ${#NOTES[@]} notes"
if [ ${#FAILED[@]} -gt 0 ]; then
  echo "pre-push: failed: ${FAILED[*]}. Fix and push again; bypass once: git push --no-verify" >&2
  exit 1
fi
exit 0
