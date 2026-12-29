PY ?= .venv/bin/python

all: events prices analysis site

setup:
	uv venv .venv --python 3.12 && uv pip install --python $(PY) -r requirements.txt

events:   ; $(PY) src/fetch_events.py
prices:   ; $(PY) src/fetch_prices.py
analysis: ; $(PY) src/analyze.py
site:     ; $(PY) src/build_site.py && $(PY) src/build_primer.py

.PHONY: all setup events prices analysis site
