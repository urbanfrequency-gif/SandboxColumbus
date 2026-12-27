# PROJECT: Sandbox

See open land in downtown Columbus, Ohio, and test what could be built on it.

**Open the map: https://urbanfrequency-gif.github.io/SandboxColumbus/**

![3D map of downtown Columbus with open land in red](img/share.jpg)

## What you can do
- Browse 1,006 pieces of open land: parking lots, vacant land and other unbuilt parcels.
- Search by street, owner or parcel number.
- Test a building in 3D. Set the floors, the share of the lot built on and the rent, then see the building size, apartments and yearly rent.
- Pick a shape (box, courtyard or tower) and an apartment mix.
- Combine up to 10 neighboring lots.
- Share a link that opens the same building.

Built by [Cybil Bailey](https://www.linkedin.com/in/cybil-bailey/).

## Good to know
This is a planning tool for early study. It is not an appraisal, legal description or financial advice. The box shape shows the most you could build at your settings, not a legal limit. The math and its sources are under **About** on the map. Property records are a snapshot from December 2026.

## Data and credits
- Parcels, owners, sales and land values: Franklin County Auditor
- Zoning and design guidelines: City of Columbus
- Building heights and shapes: Franklin County footprints and USGS 3D Elevation Program LiDAR (flown 2022)
- Parks, water, streets and rail: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the [Open Database License](https://opendatacommons.org/licenses/odbl/)
- Rent and apartment sizes: Zillow Rental Manager (Data Provided by Zillow Group) and RentCafe, listed with dates under About
- Map software: [MapLibre GL JS](https://maplibre.org/)

## What is in this repository
| Folder or file | What it holds |
|---|---|
| `index.html` | The whole site. There is no build step; GitHub Pages serves the `main` branch. |
| `data/` | Files the map loads, including `assumptions.json` with every number behind the math |
| `raw/` | Source exports the data files are made from |
| `scripts/` | Python scripts that build `data/`, and `test_page.py`, which checks the page |
| `docs/` | The build log, and notes on adding another city |
