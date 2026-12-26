PY = .venv/bin/python
OPENAPI = frontend/node_modules/.tmp/openapi.json

.PHONY: aide installer corpus warsh dev api worker site types test verifier

aide:
	@echo "make installer   dépendances, base et corpus (une fois)"
	@echo "make dev         site, API et worker : http://localhost:5173"
	@echo "make corpus      reconstruit le corpus depuis sources/"
	@echo "make warsh       télécharge la lecture Warsh (usage local) puis reconstruit le corpus"
	@echo "make types       types TypeScript de l'API"
	@echo "make verifier    tests, style et compilation du site"

installer:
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

# openapi-typescript demande TypeScript 5 : il est lancé à part des dépendances du site.
types:
	mkdir -p $(dir $(OPENAPI))
	$(PY) -c "import json; from backend.api import app; print(json.dumps(app.openapi()))" > $(OPENAPI)
	npx -y -p typescript@5 -p openapi-typescript@7 openapi-typescript $(OPENAPI) -o frontend/src/api/types.ts --default-non-nullable=true

test:
	$(PY) -m pytest -q

verifier: test
	.venv/bin/ruff check backend pistes tests
	.venv/bin/ruff format --check backend pistes tests
	cd frontend && npm run lint && npm run build
