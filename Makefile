# Thin wrappers. Without Make (for example on Windows) run: python scripts/dev.py <target>
PYTHON ?= python3
TARGETS := setup dev down build migrate health lint format typecheck test test-contracts contracts generate validate check

.DEFAULT_GOAL := help
.PHONY: help $(TARGETS)

help:
	@$(PYTHON) scripts/dev.py --help

$(TARGETS):
	@$(PYTHON) scripts/dev.py $@ $(ARGS)
