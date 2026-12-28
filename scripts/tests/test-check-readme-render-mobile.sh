#!/usr/bin/env bash
# Self-tests for scripts/check-readme-render.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CHECKER="$ROOT/scripts/check-readme-render.sh"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

fail() {
  echo "test-check-readme-render-mobile: FAIL: $*" >&2
  exit 1
}

pass() {
  echo "test-check-readme-render-mobile: PASS: $*"
}

[[ -x "$CHECKER" || -f "$CHECKER" ]] || fail "checker is missing: $CHECKER"

cat > "$TMP_DIR/valid.md" <<'EOF'
# Valid fixture

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-brightgreen)](https://example.com)
EOF
if ! output="$(bash "$CHECKER" "$TMP_DIR/valid.md" 2>&1)"; then
  printf '%s\n' "$output"
  fail "valid README fixture was rejected"
fi
pass "accepts a minimal valid README"

cat > "$TMP_DIR/missing-h1.md" <<'EOF'
A README without a top-level heading.

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-brightgreen)](https://example.com)
EOF
if output="$(bash "$CHECKER" "$TMP_DIR/missing-h1.md" 2>&1)"; then
  fail "README without H1 unexpectedly passed"
fi
grep -q "missing H1 heading" <<<"$output" || {
  printf '%s\n' "$output"
  fail "missing-H1 diagnostic was not emitted"
}
pass "rejects a missing H1 heading"

cat > "$TMP_DIR/unclosed-fence.md" <<'EOF'
# Unclosed fence

```text
unfinished
EOF
if output="$(bash "$CHECKER" "$TMP_DIR/unclosed-fence.md" 2>&1)"; then
  fail "README with an unclosed fence unexpectedly passed"
fi
grep -q "unclosed fenced code block" <<<"$output" || {
  printf '%s\n' "$output"
  fail "unclosed-fence diagnostic was not emitted"
}
pass "rejects an unclosed fenced code block"

cat > "$TMP_DIR/mobile-warning.md" <<'EOF'
# Mobile warning fixture

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-brightgreen)](https://example.com)

<img src="https://example.com/image.png" alt="Example" align="left">
EOF
if ! output="$(bash "$CHECKER" "$TMP_DIR/mobile-warning.md" 2>&1)"; then
  printf '%s\n' "$output"
  fail "warning-only mobile fixture should not fail"
fi
grep -q "align attribute stripped" <<<"$output" || {
  printf '%s\n' "$output"
  fail "mobile alignment warning was not emitted"
}
pass "reports mobile rendering warnings without treating them as errors"

echo "test-check-readme-render-mobile: all tests passed"
