# ShipSense 2.0 • Spatial Logistics Intelligence
A distinct, full-stack upgrade **inside the existing ShipSense repository**, using React/Vite, Three.js (true WebGL spatial scene), FastAPI, SQLite, Python/scikit-learn and historical benchmark artifacts. The original Streamlit project remains intact only as legacy reference; the new deployment does not require Streamlit.
![Actual browser-tested spatial command centre](docs/v2/screenshots/shipsense-overview.png)

**Maritime Command theme:** See [visual refresh notes and verification](docs/v2/MARITIME_COMMAND.md).

## Run locally (Windows)
The delivered archive contains the compiled frontend. Open **Anaconda Prompt**, enter the extracted project root, activate an existing Python 3.12 environment or create one:
```bat
conda activate D:\Projects\servingiq-env
cd /d D:\Projects\ShipSense-2
python -m pip install -r requirements-web.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Raw data and model training are not necessary for the dashboard. Stop with Ctrl+C.
For front-end changes (Node.js 22+):
```
cd web
npm ci
npm run build
cd ..
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Use npm run dev with the API on port 8000 for HMR. API docs at /docs; OpenAPI schema /openapi.json; health /api/health.
## Deploy later
```
docker build -t shipsense-v2 .
docker run --rm -p 8000:8000 shipsense-v2
```
Build/publish-ready Dockerfile, non-root runtime and healthcheck. No Docker build or cloud production deployment has been claimed unless separately verified.
## Reproduce benchmarks
```
python -m pip install -r requirements-benchmark-v2.txt
python -m src.benchmark_v2 --download
python -m src.build_v2_database
```
Raw input files (~20 MB) remain in ignored data/benchmark_cache. The source hash is checked before use. The API reads immutable SQLite snapshots and validates artifact hashes on startup. See [validation](docs/v2/VALIDATION.md) and [data licenses](docs/v2/DATA_AND_LICENSE.md).
## Tests
```
python -m pip install pytest httpx
python -m pytest -q tests/test_benchmark_v2.py tests/test_web_api.py
```
CI config also builds React and Docker. No live logistics claims or commercial usage rights asserted.
