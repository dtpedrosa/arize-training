.PHONY: setup doctor hub check assets help
PY := .venv/bin/python

help:
	@echo "make setup    create .venv, install dependencies, create .env, run the doctor"
	@echo "make hub      start the demo hub at http://localhost:8090 (dry run by default)"
	@echo "make doctor   check Python, dependencies, credentials, ax CLI and free ports"
	@echo "make check    offline self-test of all seven vertical demos"
	@echo "make assets   upload Prompt Hub prompts and eval datasets to Arize (needs credentials and ax)"

setup:
	./setup.sh

doctor:
	$(PY) scripts/doctor.py

hub:
	$(PY) hub/app.py

check:
	./scripts/check.sh

assets:
	./scripts/assets.sh
