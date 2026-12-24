# Rebuild everything from the raw downloads. `make all` on a clean clone is the
# whole pipeline: fetch -> clean -> quality -> figures -> forecast -> report.
PY ?= python3

.PHONY: all data clean-data quality figures forecast report test clean

all: data quality forecast figures report

data:
	$(PY) -m pipeline.cli fetch
	$(PY) -m pipeline.cli clean

clean-data:
	$(PY) -m pipeline.cli clean

quality: data
	$(PY) -m pipeline.cli quality

figures: data
	$(PY) -m pipeline.cli figures

forecast: data
	$(PY) -m pipeline.cli forecast

report: quality figures forecast
	$(PY) -m pipeline.cli report

test:
	$(PY) -m pytest -q

clean:
	rm -rf data/raw data/processed figures/*.png reports/*.md
