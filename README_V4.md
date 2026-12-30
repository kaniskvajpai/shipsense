# Upgrade an existing ShipSense Atlas installation

1. Stop the running server (Ctrl+C in VS Code CMD).
2. Extract **all contents** of the v4 patch into your existing `ShipSense-2` project root. Allow replacement; preserve `.venv` and `benchmarks/v2`, `benchmarks/v3`.
3. Install new pinned inference/runtime dependencies (internet required once):
   ```cmd
   .venv\Scripts\python.exe -m pip install -r requirements-web.txt
   ```
4. Run `START_WEB.bat` (local assistant) or `START_GEMINI_FREE.bat` (explicitly verified unbilled free Gemini project; masked key entry). No key is saved. Do not enable billing. The model data stays local; Gemini optional intent classification sends only the question with opt-in.
5. Open http://127.0.0.1:8000 and press Ctrl+F5. Delivery times → Estimate a new delivery; Demand → Forecast next day, Solve city allocation; Routes → expanded benchmark; Warehouses → Solve scenario. No npm or model retraining needed if the patch includes `web/dist` and `benchmarks/v4`.

On a new machine use `py -3.12 -m venv .venv` first. The patch contains the complete v4 web runtime, compiled frontend, model artifacts and unchanged v2/v3 aggregate snapshots. It does not contain raw sources, legacy models, virtual environments or credentials.

## Reproduction (separate training environment)
```
python -m pip install -r requirements-web.txt -r requirements-optimization-v4.txt
python -m src.rebuild_v4 --download
python -m pytest -q tests/test_benchmark_v2.py tests/test_web_api.py tests/test_v3.py tests/test_v4.py
```
Downloads official research data only. Large files remain `data/benchmark_cache/` ignored. The Amazon subset script streams only enough source instances to select the first 120, no full 1.8GB matrix archive needed in this run; if source order changes, it may scan further. Build manifests only after completing all stages. OR-Tools search is time-limited, so exact solver paths can vary across hardware. Rebuilding replaces v4 artifacts; v2/v3 untouched. Never load an untrusted replacement joblib file.

## Docker / optional PostgreSQL
`docker build -t shipsense-v4 .` then `docker run --rm -p 127.0.0.1:8000:8000 shipsense-v4`. Docker explicitly disables Gemini. Default local telemetry SQLite is writable under `/var/lib/shipsense`; bind mount a volume if persistence is wanted. Optional `compose.yaml` adds PostgreSQL for aggregate telemetry: set `POSTGRES_PASSWORD` in local shell (don't commit) and `docker compose up --build`. It does not expose PostgreSQL outside the network. A browser demo does not need PostgreSQL, Redis, Kubernetes or paid hosting. Container and Postgres integration require Docker on the operator computer; not verified in the current cloud sandbox, automated container smoke configured in CI. Public deployment requires HTTPS, ingress limits, auth for non-public operational data, legal data-use review, and independently tested environment. No public deployment has been performed.

## Verification on the delivered build
- 16 pytest checks pass, including true new-input inference, point-in-time workload test, feature validation, allocation/capacity constraints, route benchmark integrity, public Gemini off, request limits, scenario sensitivity and SQLite observation storage.
- Browser tests on desktop and mobile cover all seven pages including Atlas geography/3D/replay, offline tile fallback, actual model inference, multi-city forecast/allocation, capacity scenario, Copilot navigation and weather panel. Final build also verifies executive note download and cost stress scenario via real browser interaction.
- Local 24-request, four-concurrent-client actual HTTP inference smoke passed (unique prediction IDs). Performance varies by machine; not a public load-test certification.
- Current Windows run and Docker/PostgreSQL integration still require operator verification. The existing free Gemini key previously worked on the Atlas release; v4 uses the same optional endpoint with masked entry and unchanged local numerical grounding. Real v4 key not available on the test computer.
- Additional Greek research dataset endpoint was inaccessible (HTTP 403); the volume constraint experiment instead uses actual Amazon package dimensions and executor volume. No other dataset is falsely claimed.
