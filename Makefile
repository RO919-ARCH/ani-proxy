PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin

.PHONY: install uninstall check

install:
	install -Dm755 ani-proxy "$(DESTDIR)$(BINDIR)/ani-proxy"

uninstall:
	rm -f "$(DESTDIR)$(BINDIR)/ani-proxy"

check:
	bash -n ani-proxy
	@if command -v shellcheck >/dev/null 2>&1; then \
		shellcheck ani-proxy; \
	else \
		echo "shellcheck not installed; skipped"; \
	fi
