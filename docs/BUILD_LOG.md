# Build log
## v0.1 (Dec 15, 2026) Discovery District preview
5 launch sites (DD-01..DD-05), 496 other candidate lots, 5,311 unbuilt-land pieces as context, phone bottom sheet / desktop side panel, per-site links (#dd-01), About page. No street basemap yet. Placeholders: zoning, cost, rent, "Built by".
Needs from owner: building footprints (Roof_Height, Base_Elev, Roof_Elev), zoning layer, name/link, rent and cost assumptions, blurb review.

## v0.3 (Dec 16, 2026) Layout from the owner's sketch
Home page (welcome, city pills, features, key sites, mini map), 2D map with Layers panel (existing buildings and neighborhood overlay shown as disabled, "needs footprints" / "coming"), tilted 3D site view with an illustrative block (open land stacked 5 and 12 floors; not a zoning envelope). Routes: #home, #map, #dd-01. Multi-city ready: edit CITIES in index.html (New York listed as "coming later"). Also pushes v0.2 rent/zoning popups and data/assumptions.json into the repo.

## v0.4 (Dec 17, 2026) Existing buildings in 3D
data/buildings.geojson: 3,917 county footprints converted from EPSG:3735 to lat/long, Roof_Height (ft) converted to meters (property h), 6 buildings with no height default to 10 ft. Shown extruded in the 3D site view; "Existing buildings (outlines)" toggle in Layers on the 2D map (off by default). Base_Elev not used (all buildings extruded from the map surface).

## v0.5 (Dec 17, 2026) Show every unbuilt-land piece
Owner feedback: the map hid sites they deemed eligible because lots were pre-filtered to parking/vacant classes. data/lots.geojson now holds all 5,311 pieces from raw/developable_land_full_data_v1.geojson (no class filter), with ADDRESS, OWNER, ACRES, CLASS, CONDO, SALEDATE, SALEPRICE, LAND (county land value), CLUSTER_ACRES. Color tier is by the piece's own acres (prime 0.5+, infill 0.1-0.5, small <0.1); cluster size is not used for color because touching pieces chain into 270-acre blobs. Layers: three size toggles plus "Include condominium pieces". Gray context layer and data/context.geojson removed (redundant). Every piece is clickable.
