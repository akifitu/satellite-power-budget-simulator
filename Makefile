PYTHON ?= python3

.PHONY: test simulate

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

simulate:
	PYTHONPATH=src $(PYTHON) -m power_budget_simulator.cli simulate --data-dir data --export-dir reports

