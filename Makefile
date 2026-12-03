# Lối tắt cho máy có make. Windows: dùng python run.py <lệnh>.
PYTHON ?= python3
M ?=

.PHONY: setup data analysis report check test export

setup data analysis report test export:
	$(PYTHON) run.py $@

check:
	$(PYTHON) run.py check $(M)
