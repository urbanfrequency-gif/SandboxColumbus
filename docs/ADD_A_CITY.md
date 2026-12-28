# Adding a city

The page is one file, `index.html`. Each city needs a data folder and a `CITIES` entry, plus the page changes listed below. The current page only runs one city: `CITY` is fixed to `columbus` and the city buttons do nothing yet.

## Data files per city
| File | What it holds |
|---|---|
| `lots.geojson` | One feature per open piece. KEY, PARCELID, ADDRESS, OWNER, SF, ACRES, PARCEL_ACRES, CLASS, CONDO, UNITS, SALEDATE, SALEPRICE, LAND, TIER (prime 0.5+ ac, infill 0.1+, small), DD, PZ, MINF |
| `buildings.geojson` | Footprints with `h` = roof height in meters, `b` = base height for skybridges, `on` = lots the building stands on |
| `flat.geojson` | Flat 2D building outlines plus context outside the lots (scripts/build_flat.py, run last) |
| `land.geojson` | Optional look, required file: `k` = `park` or `water` (scripts/build_land.py); use an empty FeatureCollection if there is none |
| `streets.geojson` | Street names, bridges and highways (scripts/build_streets.py); use an empty FeatureCollection if there is none |
| `neighbors.json` | `nb`: indexes of pieces touching or within 25 ft. `over`: overlapping pairs that can't be combined |
| `assumptions.json` | efficiency, units (name, sf, share, monthly rent), shape, rent_sources, zoning_sources |

All coordinates are lat/long (EPSG:4326). Measure area and distance in the local State Plane system in feet, never in degrees.

## Order of work
1. Pick a small pilot area. Export parcels and footprints for it.
2. Write a city version of `scripts/build_lots.py`, then `scripts/owner_names.py` (one name per owner; needs its own list for each city) and `scripts/build_neighbors.py` on the result (its projection and paths are set for Columbus).
3. Do the page changes below.
4. Run `scripts/test_page.py`, look at the screenshots, update the private preview, then go public only when the owner says so.

## Page changes needed before a second city works
- Make `CITY` switchable and wire the city buttons. Reset search, selection and map bounds on switch.
- Add the city to links, for example `#nyc-p-...`. Keep old Columbus links (`#p-...`) working.
- Move `zoning()` text, minimum floors, `parcelLink()` (county auditor links), rent wording (ZIP 43215, the per-type rents), sources and the About text into per-city settings. They are Columbus-only today.
- Replace fixed "Columbus" wording on the home page, in the page's link preview tags and in the still pictures (`img/home-3d.jpg`, `img/share.jpg`).
- `FT_FLOOR`, `MAX_FLOORS` (20), `START_COVER` (65%) and `MAX_LOTS` (10) are global. Decide which should vary by city.

## Lessons from Columbus
- The county's ACRES field is the whole parcel, not the open part. Measure the shapes.
- Don't filter by land class unless the owner asks. The current Columbus sites were curated by the owner in QGIS.
- Stacked condo records share one shape. Collapse identical shapes, but never merge neighboring lots in the data.
- Check overlaps before combining, or land gets counted twice.
- Efficiency cancels out when unit size is derived from it. Don't present that as a low-high range.
- Say plainly when zoning is unverified. Never label an assumed height as a zoning limit.
- Compare building heights with LiDAR or a recent aerial photo before launch. County outlines sometimes lump a tower and a low building together at one height.
- Some open lots have no tax parcel. Add them by hand in a separate raw file (`raw/added_lots.geojson` in Columbus) and show owner and parcel number as not on record.
