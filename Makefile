# Y7 OS — Makefile
# github.com/yahyasaqban-lab/y7os

.PHONY: install uninstall test lint clean help setup-hooks iso deb archive

VERSION := $(shell cat VERSION)
PREFIX  ?= /usr/local/bin
LIBDIR  ?= /usr/local/lib/y7os
ETCDIR  ?= /etc/y7

TOOLS = y7 y7-ai y7-models y7-status y7-doctor y7-update y7-code y7-web \
        y7-backup y7-backup-drive y7-agents y7-rag y7-serve y7-voice \
        y7-bench y7-lang y7-driver y7-antigravity y7-install-devops y7-install-anolisa

help:
	@echo ""
	@echo "  Y7 OS v$(VERSION) — Local-First AI Stack for Linux"
	@echo ""
	@echo "  make install      Install Y7 CLI tools, libs & locales to $(PREFIX)"
	@echo "  make uninstall    Remove Y7 tools and libraries"
	@echo "  make test         Run shell & Python test suites"
	@echo "  make lint         Lint all shell scripts with ShellCheck"
	@echo "  make deb          Build Debian .deb package (dist/y7os-tools_$(VERSION)_all.deb)"
	@echo "  make iso          Build Debian Bookworm live ISO"
	@echo "  make setup-hooks  Install pre-commit hooks"
	@echo "  make clean        Remove build artifacts & temp files"
	@echo ""

install:
	@echo "Installing Y7 OS v$(VERSION)..."
	@sudo install -d "$(PREFIX)" "$(LIBDIR)/lib" "$(LIBDIR)/locales" "$(ETCDIR)"
	@sudo install -m 0644 VERSION "$(LIBDIR)/VERSION"
	@sudo install -m 0644 VERSION "$(ETCDIR)/VERSION"
	@sudo install -m 0644 lib/y7-common.sh "$(LIBDIR)/lib/y7-common.sh"
	@sudo install -m 0644 lib/y7_web_server.py "$(LIBDIR)/lib/y7_web_server.py"
	@sudo install -m 0644 locales/en.sh "$(LIBDIR)/locales/en.sh"
	@sudo install -m 0644 locales/ar.sh "$(LIBDIR)/locales/ar.sh"
	@for tool in $(TOOLS); do \
		sudo install -m 0755 "tools/$$tool" "$(PREFIX)/$$tool" && \
		echo "  Installed: $$tool"; \
	done
	@echo "Done. Run 'y7 doctor' or 'y7 status' to verify."

uninstall:
	@echo "Removing Y7 tools and libraries..."
	@for tool in $(TOOLS); do \
		sudo rm -f "$(PREFIX)/$$tool" && \
		echo "  Removed: $$tool"; \
	done
	@sudo rm -rf "$(LIBDIR)"
	@echo "Done."

test:
	@echo "=== Running Installer & CLI Test Suite ==="
	@bash tools/test-installer.sh all
	@echo ""
	@echo "=== Running Web Control Center Security & Unit Tests ==="
	@python3 -m unittest discover -s tests -v

lint:
	@echo "Checking scripts with ShellCheck..."
	@command -v shellcheck >/dev/null || { echo "Install shellcheck: apt install shellcheck / brew install shellcheck"; exit 1; }
	@shellcheck -x -P SCRIPTDIR tools/y7 tools/y7-ai tools/y7-models tools/y7-status tools/y7-doctor tools/y7-update tools/y7-web tools/y7-rag tools/y7-serve tools/y7-lang tools/y7-install tools/y7-backup-drive tools/test-installer.sh lib/*.sh locales/*.sh iso/*.sh packaging/deb/*.sh packages/uta/install.sh etc/profile.d/y7-motd.sh
	@echo "All ShellCheck checks passed!"

deb:
	@bash packaging/deb/build-deb.sh

setup-hooks:
	@echo "Setting up pre-commit hooks..."
	@command -v pre-commit >/dev/null || { echo "Install pre-commit first (pipx install pre-commit)"; exit 1; }
	@pre-commit install
	@echo "Pre-commit hooks installed!"

iso:
	@echo "Building Y7 OS v$(VERSION) ISO..."
	@bash iso/build.sh

archive:
	@echo "Archiving current build..."
	@mkdir -p iso/archive
	@cp iso/*.iso iso/archive/ 2>/dev/null || echo "No ISO files to archive"
	@echo "Done."

clean:
	@rm -rf dist/ build/ *.tmp *.log
	@rm -rf /tmp/y7os-iso-build 2>/dev/null || true
	@echo "Cleaned."
