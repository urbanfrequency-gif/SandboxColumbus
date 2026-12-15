# Sandbox Columbus

An interactive map of redevelopable land (surface parking lots and vacant land) in downtown Columbus, Ohio. Pilot area: Discovery District. Next: CBD, Arena District, Franklinton, Brewery District.

- `index.html` — the map (MapLibre GL). Served by GitHub Pages.
- `data/` — web data: `sites.json`, `sites.geojson` (5 launch sites), `lots.geojson`, `context.geojson` (all unbuilt land), `candidate_lots.geojson` (532 candidate lots with cluster/tier), `candidate_lots_prime.csv`, `dd_site_parcels.json` (parcel IDs per site).
- `raw/` — source exports: Franklin County Auditor unbuilt-land layer (lat/long) and the QGIS project.
- `docs/` — agent system and data notes.
- `scripts/` — inspection helpers.

Data: Franklin County Auditor GIS (Dec 2026). Land value = LNDVAL; ignore MKT* fields (~2.86x high). Lots stay as separate shapes; cluster fields are attributes only. Planning tool, not an appraisal.
