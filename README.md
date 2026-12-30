# ShipSense 4.0 · Logistics Atlas

A historical logistics decision-support research application, with **real server-side ML inference**, multi-city data validation, optimization and a distinct map-first Atlas UI. This is a portfolio research system, **not live delivery tracking or a production logistics operator**.

[Windows quick start](README_V4.md) · [Architecture and model card](docs/v4/ARCHITECTURE.md) · [Research data and limits](docs/v2/DATA_AND_LICENSE.md) · [Prior v3 documentation](README_V3.md)

![ShipSense Atlas — actual running application](docs/v4/screenshots/atlas.png)

## What the seven modules do
- **Atlas:** historical Yantai geography and hypothetical sites, optional 3D and route replay.
- **Overview:** original benchmark briefing, downloadable evidence.
- **Delivery times:** actual trained model inference for new hypothetical acceptance-time inputs; portable multi-city and Yantai specialist models, independent calibration, regional error and telemetry.
- **Demand:** server-side next-day forecast from 14 observed prior days, multi-city benchmark; integer rider budget allocation and uniform comparison.
- **Routes:** original 13 visual replays, expanded 120-route benchmark, independent OR-Tools volume-constrained fleet scenarios.
- **Warehouses:** fixed train-only candidate sites, capacity-constrained assignment, assumed distance/demand stress, separate real travel-time matrix experiment.
- **Costs:** sensitivity, break-even and nine-condition minimax regret under explicit cost assumptions; not measured profit or learned dynamic pricing.

## Evidence at a glance
- Training sources: Yantai + Chongqing; Shanghai is an untouched external evaluation of the portable ETA model. Jilin was previously inspected and is a stress test. Raw inputs not redistributed.
- Portable model: 420,662 training rows; Yantai later MAE 115.98 min, Chongqing 216.77, Jilin 97.72, Shanghai 68.61 vs a 106.91-min global median baseline. These are different domains and not interchangeable targets. Shanghai is not used for fit, tuning or interval calibration.
- Yantai specialist: retrospective later MAE 102.46 min vs original v2 106.19 on the same inspected dates; specialist 89.91% coverage, mean range 426.35 min. A modest improvement, with considerable uncertainty; not a new independent test.
- Multi-city demand: historical next-day MAE 10.08 vs 14.73 last-week in Yantai, 24.62 vs 48.40 Chongqing, 39.89 vs 57.62 Shanghai. Shanghai upper coverage 73.97% is a major generalization limitation.
- 120 expanded Amazon research routes: two-start search eliminates modeled late stops versus 24 on driver sequence, but drives longer (24,742.0 vs 23,853.3 matrix minutes). Objective improves on 51/120 driver sequences and 120/120 nearest-next baselines. No actual operational savings.
- 13/13 hypothetical capacitated route scenarios returned feasible OR-Tools solutions under stated volume assumptions, not proof of optimality.

## Real inference and constrained planning
![ETA inference — actual model output](docs/v4/screenshots/inference.png)
![Capacity-constrained rider planning](docs/v4/screenshots/allocation.png)

## Run locally from GitHub
Python 3.12 and Node 22; no training required.
```bash
git clone https://github.com/kaniskvajpai/shipsense.git
cd shipsense
python -m venv .venv
# Activate the environment (Windows CMD: .venv\Scripts\activate)
python -m pip install -r requirements-web.txt
cd web
npm ci
npm run build
cd ..
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. See [README_V4.md](README_V4.md) for the Windows patch flow, tested source data, and Docker. No Conda, no Google Colab, no paid API. The optional Gemini free project is only a grounded intent classifier; no keys stored, public Docker mode disables Gemini.

Previous source/benchmark versions are preserved for research continuity. [Legacy README and retrospective claims](docs/v4/LEGACY_README.md) are not current v4 validation.
