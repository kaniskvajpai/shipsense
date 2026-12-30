# ShipSense v4 architecture / model card

## System design
```mermaid
flowchart LR
  S[Official research files] --> V[Hash verification / schema and time checks]
  V --> F[Point-in-time workload features / rolling historical volume panel]
  F --> T[Offline training / select / calibrate / evaluate]
  T --> R[Versioned model bundles + manifests]
  V --> O[Offline routing and facility benchmarks]
  O --> A[Immutable aggregate snapshots]
  R --> API[FastAPI modular monolith]
  A --> API
  API --> UI[React Atlas seven modules]
  API --> Q[Constrained scenario solvers]
  API --> SQL[Local SQLite or optional PostgreSQL telemetry]
  API --> W[Cached separate current weather]
  API --> G[Opt-in free Gemini intent classifier: local only]
```

Release phases: data ingestion/validation; offline fit and versioned artifact; production-style server inference; optimization; observability; container CI. Deployment is not equivalent to serving real data. We intentionally keep one modular process, in-memory immutable artifact cache and bounded provider calls. No artificial Kafka/Redis/Kubernetes; these would add operational failure modes without a real event stream or concurrency requirement. A multi-instance deployment needs external/global rate limits and secrets management, separately authorized data ingestion and database migrations. Local telemetry stores model version, latency, request ID, created time and a boolean input flag, not raw user inputs, revenue, shipment IDs or keys. Retention 30 days when predictions arrive; only aggregate 24h exposed. No real ground-truth outcomes measured in production.

## ETA modeling
Prediction target accept-to-complete minutes, not promised/customer order date. Workload is calculated strictly before acceptance, grouping city/courier and excluding same-timestamp ties. Completed events include only completed earlier than the prediction timestamp. Raw accepted GPS after acceptance is not used; use planned straight-line distance or missing. All earlier task counts reflect dataset coverage, not necessarily every active job. No weekdays/calendar year inferred from bare month-day strings. Choose models on Aug19–Sep05; fit earlier than Aug19, calibrate Sep06–Sep24; exclude labels completing across each boundary. Later Sep25+ source-city holdout. Two earlier rolling development folds. Training sampled up to 300k per city for portable model. Compare distance/hour/type model vs workload HGB depth variants; 0.05/0.95 models and independent conformal-style residual adjustment by workload group (empirical only). No guarantee under dependence or shift. Test Shanghai all records only after frozen choices; Jilin already inspected; Yantai dates were inspected in v2 so call it retrospective. Yantai specialist uses lat/lng, workload, type/time/distance. New input coordinates only in explicit specialist mode; no raw identifiers, future GPS, or private credentials. Model registry is immutable local files and SHA-256, not a hosted experiment service. API loads trusted joblib bundles on startup, verifies hashes and scikit-learn version; training and inference share feature schema. For truly independent future data, pre-register evaluation before improvements and use authorized new dates/cities.

## Decisions and uncertainty
Demand selection among historical rules on Yantai/Chongqing development, 14 past counts; empirical upper residual buffer from separate calibration. Shanghai is independent; upper coverage poorer, do not extrapolate confidently. Integer rider allocation optimizes predicted uncovered orders at fixed capacity/budget. Historical actual counts used only as replay outcomes, not selection. Uniform same-budget comparison is deterministic. A fixed per-rider order count is hypothetical and ignores shifts/skills/travel.

Expanded routing: deterministic first 120 Amazon training-area matrix instances (not random representative sample); route-level time-window objective, two starts, actual sequence scored afterwards. Separate 13-route OR-Tools pilot uses actual package volumes and split hypothetical vehicle capacities, soft late windows and hard volume. This is not actual multi-vehicle dispatch or official challenge leaderboard. Facility LP assigns aggregate historical demand to previously chosen sites with assumed capacity and distance stress. Separate Amazon matrix facility exercise splits stops into development and test subsets; not Yantai road cost. Costs use CU, no actual revenue, lease or elasticity data.

## Guardrails / operational tests
Pydantic range and shape validation, bounded POST size, process-local rate limiting, read-only snapshot DB, request ID/security headers, hidden local Gemini key, public container mode disables Gemini, weather cache/stale label, no raw source publication. No public auth implemented for read-only portfolio mode; add auth before actual private operations. CI checks integrity, leakage, API, model inference, workload, input validation, optimizer feasibility, browser smoke and Docker health. Local Docker not available; Docker and Postgres integration require verified execution. Future priorities: authorized event ingestion/outcome feedback, group drift calibrated on real data, real warehouse sites and lease/road cost, production incident response, audited data licensing; paid tools are not required for this portfolio.
