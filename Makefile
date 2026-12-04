# generate writes the pages. validate measures them and writes tasks.jsonl.
PYTHON ?= .venv/Scripts/python.exe

.PHONY: generate validate eval web

generate:
	$(PYTHON) -m generator

validate:
	$(PYTHON) -m pytest tests -q
	$(PYTHON) -m generator.validate

eval:
	$(PYTHON) -m eval

web:
	$(PYTHON) web/prepare_data.py
	cd web && npm run build
