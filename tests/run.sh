#!/usr/bin/env bash
# tests/run.sh — poster layout-diagnostics regression suite.
#
# Compiles the synthetic probe, runs the full query -> checker pipeline, and
# asserts the checker's verdict on the probe plus three hand-written fixtures.
# Each check asserts an EXPECTED exit code: the probe and the uneven/compressed
# fixtures are deliberately bad layouts, so the checker SHOULD return 1 (FAIL);
# the balanced fixture SHOULD return 0 (PASS). The suite passes only if every
# check matches its expected code.
#
# Usage:  bash tests/run.sh
# Needs:  typst (>= 0.14), python3, tools/poster-check.py

set -u
cd "$(dirname "$0")/.." || exit 2   # repo root — typst needs --root .

pass=0
fail=0

# check <label> <expected-exit> <command...>
check() {
  local label="$1" expected="$2"
  shift 2
  "$@" >/dev/null 2>&1
  local got=$?
  if [ "$got" -eq "$expected" ]; then
    echo "  ok   $label (exit $got)"
    pass=$((pass + 1))
  else
    echo "  FAIL $label (expected $expected, got $got)"
    fail=$((fail + 1))
  fi
}

tmp_pdf=/tmp/paper-typoster-test.pdf
tmp_json=/tmp/paper-typoster-test.json

echo "== compile probe =="
check "probe compiles" 0 \
  typst compile --root . tests/poster-layout-probe.typ "$tmp_pdf"

echo "== probe pipeline (query -> checker; probe is intentionally uneven -> FAIL) =="
typst query --root . tests/poster-layout-probe.typ '<paper-typoster-layout>' \
  --field value --one --format json >"$tmp_json" 2>/dev/null
check "probe checker reports FAIL" 1 \
  python tools/poster-check.py "$tmp_json" --rules tools/poster-rules.toml

echo "== fixtures =="
check "fixture uneven -> FAIL" 1 \
  python tools/poster-check.py tests/fixtures/layout-uneven.json --rules tools/poster-rules.toml
check "fixture balanced -> PASS" 0 \
  python tools/poster-check.py tests/fixtures/layout-balanced.json --rules tools/poster-rules.toml
check "fixture compressed -> FAIL" 1 \
  python tools/poster-check.py tests/fixtures/layout-compressed.json --rules tools/poster-rules.toml

rm -f "$tmp_pdf" "$tmp_json"

echo ""
echo "== summary: $pass passed, $fail failed =="
if [ "$fail" -eq 0 ]; then
  echo "ALL PASS"
  exit 0
else
  echo "FAILURES"
  exit 1
fi
