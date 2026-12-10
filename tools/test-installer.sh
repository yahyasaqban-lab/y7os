#!/usr/bin/env bash

################################################################################
# Y7 OS Installer & CLI Test Suite
#
# Usage:
#   bash tools/test-installer.sh [all|syntax|dry-run|features|cli|content]
################################################################################

set -euo pipefail

TEST_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${TEST_SCRIPT_DIR}/.." && pwd)"
readonly TEST_SCRIPT_DIR REPO_ROOT
readonly Y7_INSTALL="${TEST_SCRIPT_DIR}/y7-install"
readonly TEST_LOG="/tmp/y7-test.log"

readonly RED=$'\033[0;31m'
readonly GREEN=$'\033[0;32m'
readonly YELLOW=$'\033[1;33m'
readonly BLUE=$'\033[0;34m'
readonly NC=$'\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0
TESTS_SKIPPED=0

: > "$TEST_LOG"

test_start() {
    echo -e "${BLUE}[TEST]${NC} $1"
    echo "[TEST] $1" >> "$TEST_LOG"
}

test_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
    echo "[PASS] $1" >> "$TEST_LOG"
    ((++TESTS_PASSED))
}

test_fail() {
    echo -e "${RED}[FAIL]${NC} $1"
    echo "[FAIL] $1" >> "$TEST_LOG"
    ((++TESTS_FAILED))
}

test_skip() {
    echo -e "${YELLOW}[SKIP]${NC} $1"
    echo "[SKIP] $1" >> "$TEST_LOG"
    ((++TESTS_SKIPPED))
}

print_summary() {
    cat <<EOF

${BLUE}════════════════════════════════════════════${NC}
${BLUE}Y7 OS Test Results Summary${NC}
${BLUE}════════════════════════════════════════════${NC}
  Passed:  ${TESTS_PASSED}
  Failed:  ${TESTS_FAILED}
  Skipped: ${TESTS_SKIPPED}
  Total:   $((TESTS_PASSED + TESTS_FAILED + TESTS_SKIPPED))
  Log:     ${TEST_LOG}
${BLUE}════════════════════════════════════════════${NC}
EOF
}

test_syntax_all() {
    test_start "Checking Bash syntax across tools/, lib/, locales/, iso/, packaging/..."
    local failed=0
    local f
    for f in \
        "${REPO_ROOT}"/tools/y7 \
        "${REPO_ROOT}"/tools/y7-* \
        "${REPO_ROOT}"/lib/*.sh \
        "${REPO_ROOT}"/locales/*.sh \
        "${REPO_ROOT}"/iso/*.sh \
        "${REPO_ROOT}"/packaging/deb/*.sh \
        "${REPO_ROOT}"/packages/uta/install.sh; do
        [[ -f "$f" ]] || continue
        if ! bash -n "$f" 2>> "$TEST_LOG"; then
            echo "  Syntax error in $f" >> "$TEST_LOG"
            ((++failed))
        fi
    done

    if [[ "$failed" -eq 0 ]]; then
        test_pass "All shell scripts passed bash -n"
    else
        test_fail "${failed} script(s) failed bash -n"
    fi

    test_start "Checking Python syntax (lib/y7_web_server.py)..."
    if python3 -m py_compile "${REPO_ROOT}/lib/y7_web_server.py" 2>> "$TEST_LOG"; then
        test_pass "Python syntax valid"
    else
        test_fail "Python syntax errors found"
    fi
}

test_required_functions() {
    test_start "Checking required installer functions..."
    local required_functions=(
        "check_root"
        "detect_os"
        "detect_hardware"
        "install_base_packages"
        "install_ai_stack"
        "validate_installation"
        "main"
    )
    local missing=0
    local func
    for func in "${required_functions[@]}"; do
        if ! grep -q "^${func}()" "$Y7_INSTALL"; then
            echo "Missing function: $func" >> "$TEST_LOG"
            ((++missing))
        fi
    done
    if [[ "$missing" -eq 0 ]]; then
        test_pass "All ${#required_functions[@]} required installer functions present"
    else
        test_fail "${missing} required function(s) missing"
    fi
}

test_dry_run_modes() {
    test_start "Testing --help option..."
    if bash "$Y7_INSTALL" --help 2>&1 | grep -q "Y7 OS Installer"; then
        test_pass "--help output valid"
    else
        test_fail "--help output invalid"
    fi

    test_start "Testing piped stdin execution (curl | bash regression)..."
    if bash -s -- --help < "$Y7_INSTALL" 2>&1 | grep -q "Y7 OS Installer"; then
        test_pass "Piped stdin execution works safely under set -u"
    else
        test_fail "Piped stdin execution failed"
    fi

    test_start "Testing --dry-run --no-ask (non-root safe, zero side effects)..."
    local out
    out="$(bash "$Y7_INSTALL" --dry-run --no-ask --skip-validation 2>&1 || true)"
    echo "$out" >> "$TEST_LOG"
    if grep -q "\[DRY RUN\]" <<< "$out" && grep -q "Installation Complete" <<< "$out"; then
        test_pass "Standard --dry-run completed cleanly"
    else
        test_fail "Standard --dry-run failed"
    fi

    test_start "Testing --backend llama is respected (not overwritten by auto-detect)..."
    out="$(bash "$Y7_INSTALL" --dry-run --no-ask --backend llama --skip-validation 2>&1 || true)"
    if grep -q "user-selected AI backend: llama" <<< "$out" && grep -q "AI Backend:  llama" <<< "$out"; then
        test_pass "--backend llama is respected"
    else
        test_fail "--backend llama was overwritten"
    fi

    test_start "Testing --light skips Docker & Open WebUI while still installing AI backend..."
    out="$(bash "$Y7_INSTALL" --dry-run --no-ask --light --backend ollama --skip-validation 2>&1 || true)"
    if grep -q "LIGHT MODE: Skipping Docker" <<< "$out" && grep -q "Installing Ollama" <<< "$out" && ! grep -q "Installing Docker" <<< "$out"; then
        test_pass "--light mode skips Docker/WebUI and installs AI backend"
    else
        test_fail "--light mode behavior incorrect"
    fi

    test_start "Testing Arabic language mode (--lang ar)..."
    out="$(bash "$Y7_INSTALL" --dry-run --no-ask --lang ar --skip-validation 2>&1 || true)"
    if grep -q "تم إكمال تثبيت Y7 OS" <<< "$out"; then
        test_pass "Arabic --lang ar mode works"
    else
        test_fail "Arabic --lang ar mode failed"
    fi
}

test_content_validation() {
    test_start "Validating installer content invariants..."
    local ok=true
    grep -q "Y7 OS Configuration" "$Y7_INSTALL" || ok=false
    grep -q "docker-compose" "$Y7_INSTALL" || ok=false
    grep -q "Installation failed" "$Y7_INSTALL" || ok=false
    grep -q "فشل التثبيت" "$Y7_INSTALL" || ok=false
    ! grep -q "eval \"\$cmd\"" "$Y7_INSTALL" || ok=false

    if [[ "$ok" == "true" ]]; then
        test_pass "Installer content invariants passed (no eval, bilingual errors, config templates)"
    else
        test_fail "Installer content invariants failed"
    fi
}

test_cli_smoke() {
    test_start "Smoke-testing unified y7 hub & core CLI tools..."
    local ver
    ver="$(tr -d '[:space:]' < "${REPO_ROOT}/VERSION")"

    if bash "${REPO_ROOT}/tools/y7" version | grep -q "$ver"; then
        test_pass "y7 version matches VERSION (${ver})"
    else
        test_fail "y7 version mismatch"
    fi

    if bash "${REPO_ROOT}/tools/y7-status" --json | python3 -c "import json,sys; d=json.load(sys.stdin); assert 'ram_total_mb' in d and 'ollama' in d"; then
        test_pass "y7-status --json outputs valid JSON"
    else
        test_fail "y7-status --json failed"
    fi

    local out
    out="$(bash "${REPO_ROOT}/tools/y7-models" available)"
    if grep -q "qwen2.5:7b" <<< "$out"; then
        test_pass "y7-models available lists modern Arabic+English catalog"
    else
        test_fail "y7-models available failed"
    fi

    out="$(bash "${REPO_ROOT}/tools/y7-models" recommend)"
    if grep -q "Hardware Profile" <<< "$out"; then
        test_pass "y7-models recommend works"
    else
        test_fail "y7-models recommend failed"
    fi

    out="$(bash "${REPO_ROOT}/tools/y7-web" --help)"
    if grep -q "127.0.0.1" <<< "$out"; then
        test_pass "y7-web --help confirms localhost-only default"
    else
        test_fail "y7-web --help failed"
    fi

    if ! bash "${REPO_ROOT}/tools/y7-web" --port "9090;echo pwned" >/dev/null 2>&1; then
        test_pass "y7-web rejects non-numeric/injected --port argument"
    else
        test_fail "y7-web failed to reject invalid --port"
    fi

    out="$(bash "${REPO_ROOT}/tools/y7-rag" status)"
    if grep -q "Embed model" <<< "$out"; then
        test_pass "y7-rag status works"
    else
        test_fail "y7-rag status failed"
    fi

    # y7-doctor may return non-zero if Ollama is not installed on test runner,
    # so verify it completes full JSON output without crashing on first warning/issue!
    local doc_json
    doc_json="$(bash "${REPO_ROOT}/tools/y7-doctor" --json || true)"
    if python3 -c "import json,sys; d=json.load(sys.stdin); assert len(d['checks']) >= 5" <<< "$doc_json"; then
        test_pass "y7-doctor --json completes all checks without early set -e abort"
    else
        test_fail "y7-doctor --json aborted prematurely"
    fi
}

MODE="${1:-all}"
case "$MODE" in
    syntax)
        test_syntax_all
        test_required_functions
        ;;
    dry-run)
        test_dry_run_modes
        ;;
    features|cli)
        test_cli_smoke
        ;;
    content)
        test_content_validation
        ;;
    all)
        test_syntax_all
        test_required_functions
        test_dry_run_modes
        test_content_validation
        test_cli_smoke
        ;;
    -h|--help)
        echo "Usage: bash tools/test-installer.sh [all|syntax|dry-run|features|cli|content]"
        exit 0
        ;;
    *)
        echo "Unknown test suite: $MODE" >&2
        exit 1
        ;;
esac

print_summary
[[ "$TESTS_FAILED" -eq 0 ]]
