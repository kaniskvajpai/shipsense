# ShipSense 3.0 geographic map fix
Extract this cumulative UI patch into your existing ShipSense-2 root, allowing replacement, after Ctrl+C in VS Code. Restart:
```bat
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Ctrl+F5 in Chrome. No npm, Python packages, API key, billing or retraining needed.

- Spatial Command → Network → Geographic map: bundled Natural Earth 1:10m land/coastline, actual historical LaDe-D Yantai demand cells and candidate hub positions, local zoom and inspection. Approximate geography, not street geometry; not live orders or GPS.
- Online street map: optional OpenFreeMap/OSM vector tile service; constrained existing connection policy, no key required. Layout fix ensures explicit dimensions; error/timeout returns to usable offline geographic view. Availability depends on provider and connection.
- Natural Earth data is public domain: https://www.naturalearthdata.com/about/terms-of-use/ . Source file https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_land.geojson ; source SHA-256 is in web/src/geo/yantai-land.json; regional clip built by src/build_regional_basemap.py . Attribution visible in map.
- Existing benchmarks, backend, weather and Copilot unchanged. Earlier unified 7-page UI included.
