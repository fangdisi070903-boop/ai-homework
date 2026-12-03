PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: venv install test eval verify run reset llm-smoke clean

venv:
	python3 -m venv .venv

install: venv
	$(PIP) install -r requirements.txt

test:
	$(PY) -m pytest -q

eval:
	$(PY) harness/run_eval.py

verify:
	bash scripts/verify.sh

run:
	$(PY) -m uvicorn app.main:app --reload

reset:
	$(PY) scripts/reset_data.py

llm-smoke:
	$(PY) scripts/llm_smoke.py

clean:
	rm -rf .venv .pytest_cache
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
