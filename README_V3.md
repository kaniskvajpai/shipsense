# ShipSense 3.0

**Latest UI:** [Logistics Atlas (all seven modules)](README_ATLAS.md). The default map is now offline geography and the header contains Weather, How to use, and Ask Copilot.
Spatial Command Centre + live weather + validated data Copilot + independent real-city benchmark. See [implementation, sources and limitations](docs/v3/README.md).
## Run on Windows in VS Code
If you already have ShipSense-2 and .venv, stop Uvicorn (Ctrl+C), extract the upgrade patch into the project root allowing replacement, and restart with the same command:
```bat
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
New laptop / fresh extracted version:
```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. The prebuilt frontend is included; no npm, Anaconda, raw dataset download, API key or training needed for the basic app. Use Ctrl+F5 if an old version is cached.
## Geographic views
The Geographic map uses a bundled Natural Earth coastline and historical demand cells, with no external network dependency. Online street map is optional OpenFreeMap/OSM and may fall back to the offline map if unavailable. See README_MAP_FIX.md.
## Optional Gemini: free project only
1. Open https://aistudio.google.com/api-keys. Confirm that the project is eligible for free access and billing is disabled. Do not activate billing or add a card.
2. Generate an API key and **keep it private**. Do not paste it into the chat, repository, React source or screenshots.
3. In VS Code terminal (cmd), stop the existing server and launch the included `START_GEMINI_FREE.bat`. The script asks you to confirm free eligibility and enters the key for the process only; no files or keys are saved. If prompted to pay or if Gemini is unavailable, cancel and use the local Copilot.
4. In the Copilot drawer, you can opt in per question to Gemini intent selection with validated local answers. With no key it works in the built-in local mode. Provider API live call has not been verified until you supply your own eligible key locally.
## Deployment later
Docker configuration supports a single FastAPI service with a compiled React frontend:
```
docker build -t shipsense-v3 .
docker run --rm -p 8000:8000 shipsense-v3
```
External deployment/Docker execution not yet performed. API model is read-only; do not expose credentials or enable private-data access. See security and limitations in docs/v3/README.md.
