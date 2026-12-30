# ShipSense Logistics Atlas — seven-module UI update

A cumulative, local upgrade of the existing ShipSense 3.0 application, not a separate project. The new atlas uses a paper/ink palette, serif typography, labeled horizontal navigation, and actual geographic demand data. Every module is structured around a practical decision.

## Already running ShipSense on Windows?
1. Stop the running server in VS Code's **Command Prompt** terminal (Ctrl+C).
2. Extract **all contents** of the Atlas patch directly into:
   `<your ShipSense-2 project root>`
   Allow replacement. Do not create another nested project folder. Preserve `.venv`, existing benchmarks and other project files.
3. Restart from the existing project root:
   ```bat
   .venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
   ```
4. Open http://127.0.0.1:8000 and press Ctrl+F5. No npm install, Conda, training or API key required for the local data assistant. The compiled assets are included.

## What can I do?
- Atlas: geography by default (offline), optional 3D and route replay; compare up to four warehouses in the scenario strip; inspect historical demand areas.
- Overview: pick a decision from the operations briefing.
- Delivery times: understand model error and range coverage in plain English; expand regional, validation and cross-city details.
- Demand: pick a historical day and region; vary assumed orders per rider-day and inspect illustrative capacity.
- Routes: compare modeled driving time and late stops; choose a route/method and play its anonymized sequence in 2D or 3D.
- Warehouses: compare hypothetical locations and straight-line distances, then open Costs.
- Costs: change cost/fee assumptions, compare break-even and contribution proxies, and reset.
- **How to use** is a contextual three-step field guide on every screen. **Ask Copilot** shows task-specific example questions and can navigate to a relevant view. Weather opens a separate city picker from any module.

## Data and scope
Historical benchmark snapshots are unchanged. Offline cartography shows Natural Earth public-domain land geometry (no invented terrain, road paths, or administrative boundaries); actual LaDe-D demand bins and hypothetical candidate hubs. The wider regional clip is reproducible with src/build_regional_basemap.py; source file and SHA-256 recorded in web/src/geo/yantai-land.json. Online street map is optional OpenFreeMap/OpenStreetMap, with automatic offline fallback. Online provider availability is not guaranteed. Route points are anonymized historical coordinates, not real street geometry or live vehicles. Weather is separate current model estimates (Open-Meteo). No real deliveries, staffing, profits or operational savings are claimed.
The Copilot uses validated local benchmark values; no LLM by default. Optional Gemini remains locally configured only for an explicitly confirmed eligible unbilled free project per README_V3.md; no billing or card. Do not expose a private key in a public deployment. Actual Gemini use with a real key is not verified.

## Verification
- Vite production build succeeds. Existing 11 benchmark/API checks pass (including artifact integrity, weather failure/cache, local Copilot and mock optional Gemini).
- Atlas smoke: all seven desktop and all seven mobile screens, real offline geographic demand and selected hubs, zoom/inspection, blocked-online-map fallback, WebGL option, route replay, demand and cost controls, guide, weather panel and Copilot navigation.
- Not verified: Windows run after this patch, live Gemini key, online basemap provider availability, Docker image build or public hosting.
- Source: `tests/atlas_ui_smoke.py` runs the built app through FastAPI; CI points to this test instead of the earlier dark-theme selectors.
