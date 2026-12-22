# mimic: `make run` sets everything up (first time only) and launches the UI.

# Any of these Pythons works; override with: make run PYTHON=/path/to/python3.12
PYTHON ?= $(shell command -v python3.12 || command -v python3.11 || command -v python3.13)
VENV   := .venv
BIN    := $(VENV)/bin
STAMP  := $(VENV)/.installed

.PHONY: run setup test segment clean distclean help

help:
	@echo "make run        set up (first time) and launch the UI"
	@echo "make setup      create the venv and install dependencies only"
	@echo "make test       run the tests"
	@echo "make clean      remove caches"
	@echo "make distclean  remove caches and the venv (full reset)"

run: $(STAMP)
	PYTORCH_ENABLE_MPS_FALLBACK=1 $(BIN)/python -c "from mimic.ui.app import main; main()"

setup: $(STAMP)

test: $(STAMP)
	$(BIN)/python -m pytest

# Create the venv (needs Python 3.11+).
$(BIN)/python:
	@test -n "$(PYTHON)" || { echo "Python 3.11+ not found. Install it with: brew install python@3.12"; exit 1; }
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install -U pip

# Install dependencies; reruns only when pyproject.toml changes.
$(STAMP): pyproject.toml | $(BIN)/python
	@$(BIN)/python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" || { echo "The existing .venv uses an old Python. Run: make distclean && make run"; exit 1; }
	$(BIN)/python -m pip install -e ".[eval,omnivoice,dev]"
	touch $(STAMP)

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache

distclean: clean
	rm -rf $(VENV)
