# ShipSense 3.0 — unified workspace UI update
Apply only to the existing ShipSense 3.0 project. This UI-only patch contains the updated React source and compiled frontend, not models or data.
1. Stop the running FastAPI server (Ctrl+C in VS Code Terminal).
2. Extract all files into the existing project root (where api/, web/ and .venv/ are located); permit replacing matching files.
3. Restart in the existing CMD terminal:
   `.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000`
4. Open http://127.0.0.1:8000 and press Ctrl+F5.
No npm install or Python reinstall is required. Existing datasets, metrics, API endpoints and optional free Gemini configuration are unchanged.

All seven views share the same compact icon rail, persistent top bar, Copilot entry point and visual system. Demand has historical date and region inspection with adjustable rider-equivalent capacity. Route replay has a stop-order animation and timeline in the detailed view. Pricing compares hypothetical scenario costs, break-even fee and contribution proxy with editable assumptions. All historical/simulation limitations remain.
