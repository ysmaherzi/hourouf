PY = .venv/bin/python
OPENAPI = frontend/node_modules/.tmp/openapi.json
RUNS = frontend/node_modules/.tmp/runs.json

.PHONY: help install corpus warsh dev api worker site types images test check

help:
	@echo "make install   dependencies, database and corpus (once)"
	@echo "make dev       site, API and worker: http://localhost:5173"
	@echo "make corpus    rebuild the corpus from sources/"
	@echo "make warsh     download the Warsh reading (local use), then rebuild the corpus"
	@echo "make types     TypeScript types of the API"
	@echo "make images    draw every chart of every lead as a PNG in graphs/"
	@echo "make check     tests, style and site build"

install:
	test -d .venv || python3 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt
	cd frontend && npm ci
	$(MAKE) corpus

corpus:
	$(PY) -m backend.corpus.importer

warsh:
	mkdir -p sources/kfgqpc
	curl -fsSL -o sources/kfgqpc/warshData_v10.json https://raw.githubusercontent.com/ibnhazm/KFGQPC/HEAD/warsh/data/warshData_v10.json
	$(MAKE) corpus

dev:
	$(MAKE) -j3 api worker site

api:
	.venv/bin/uvicorn backend.api:app --port 8000 --reload --reload-dir backend

worker:
	$(PY) -m backend.worker

site:
	cd frontend && npm run dev

# openapi-typescript needs TypeScript 5: it runs apart from the site dependencies.
types:
	mkdir -p $(dir $(OPENAPI))
	$(PY) -c "import json; from backend.api import app; print(json.dumps(app.openapi()))" > $(OPENAPI)
	npx -y -p typescript@5 -p openapi-typescript@7 openapi-typescript $(OPENAPI) -o frontend/src/api/types.ts --default-non-nullable=true

images:
	mkdir -p $(dir $(RUNS))
	$(PY) -m backend.export > $(RUNS)
	cd frontend && node scripts/images.mjs ../$(RUNS) ../graphs

test:
	$(PY) -m pytest -q

check: test
	.venv/bin/ruff check backend leads features tests
	.venv/bin/ruff format --check backend leads features tests
	cd frontend && npm run lint && npm run build
