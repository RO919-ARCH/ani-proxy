PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin

.PHONY: install uninstall check test

install:
	install -Dm755 ani-proxy "$(DESTDIR)$(BINDIR)/ani-proxy"

uninstall:
	rm -f "$(DESTDIR)$(BINDIR)/ani-proxy"

check:
	python3 -m py_compile ani-proxy

test: check
	python3 -m unittest discover -s tests -v
