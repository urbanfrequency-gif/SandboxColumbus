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

## v0.6 (Dec 22, 2026) Size-test box on every site
Owner request: box available for all sites, no highlighted sites. Removed the five launch sites (pins, cards, #dd-xx links); their data moved to docs/archive. Every piece opens a 3D view with floors (guideline minimum to 20) and lot-coverage sliders; size and draft rent update live. Search by street, owner or parcel.
Data fix: earlier "acres open" labels used the county's whole-parcel ACRES. lots.geojson now measures each shape. 5,311 records with identical stacked shapes combined into 2,626 pieces; touching lots are not merged (scripts/build_lots.py).
Zoning: Downtown District (H-UNLTD) matched to a simplified City boundary: 1,979 pieces in, 124 near the edge, 523 outside (zoning not looked up).
Open: rent sources, zoning outside the Downtown District, full read of CC 3359.

## v0.7 (Dec 22, 2026) Rent per sf slider
Replaced the failed-QA rent range with one estimate and a rent slider in $/sf per month (owner: developers think in rent per sf). Start $2.13 = $1,760 (Zillow 43215 apartments/condos, Dec 20, 2026) / 825 sf. 825 sf = 1,000 sf of building per unit (Census, new rentals 2024, median 1,001) x 82.5% efficiency (midpoint of owner's 80-85%). Efficiency cancels out of the starting estimate: about $21 per gross sf a year. Added apartment count.
Open: Zillow reuse terms for this page not confirmed; office and retail rents.

### v0.7.1
Rent slider switched to annual $/sf at owner request: starts at $25.60, range $15 to $48.

## v0.8 (Dec 22, 2026) Combine lots
Add lots mode: tap neighbors (touching or within 25 ft) to test them as one site; Same owner button; combined owners, land value and lot list; link per combined site (#p-AAA--BBB). Map data stays unmerged. data/neighbors.json comes from scripts/build_neighbors.py: rerun it after build_lots.py whenever the map data changes. 46 overlapping pairs are blocked. Gaps/alleys and existing buildings stay out of the box.
Check: State Auto E Broad to E Long = 10 lots, 7.64 ac, $11,166,700 land value.

### v0.8.1
Limit of 7 lots per combined site (owner request; MAX_LOTS in index.html). Same owner adds the largest neighboring lots first. State Auto now caps at 7 lots, 7.53 of 7.64 ac.

### Docs, Dec 22, 2026
Added docs/ADD_A_CITY.md and scripts/test_page.py; updated docs/AGENTS.md. No change to the page.

## v0.9 (Dec 23, 2026) Owner's curated site map
Replaced the lot data with the owner's curated map (raw/developable_land_curated_2026-12-22.geojson): 1,049 records, 1,041 pieces, 324 acres (was 2,626 pieces). Nothing added or reshaped; every remaining lot kept its link. Links to removed lots open the map instead. Removed the condo layer switch (one condo piece left). Zoning match: 769 in the Downtown District, 70 near the edge, 202 outside. 79 parking or vacant lots left the map; owner to confirm.

## v0.10 (Dec 23, 2026) Sliver cleanup
Owner confirmed all v0.9 removals. scripts/build_lots.py now trims leftover strips under 20 ft wide and scraps under 500 sf where a building was cut out of the parcel. Lots with no building cut out, and strips beside open land with the same owner, are untouched. Settings: MIN_WIDTH, MIN_PART. The raw file is unchanged, so this can be undone.

## v0.11 (Dec 23, 2026) Clean building sites
Owner request: drop the half of a lot that has a building cut out, and fill in very small cutouts. scripts/clean_shapes.py does both (SMALL = 1,000 sf and at most 10% of the lot), then the sliver trim runs. Shapes are straight cuts parallel to the lot's longest side, keeping the largest clear part. The raw file is unchanged.

### v0.11.1
Removed whole lots narrower than 10 ft (STRIP in build_lots.py), starting with the 5 ft strip at 250 E Town St the owner spotted.

### v0.11.2
Owner rule: a small lot (under 1,500 sf, LONE in build_lots.py) with no other site within 25 ft is removed. Only 500 N Fifth St qualified.

## v0.12 (Dec 23, 2026) Filled lots at Hanover and Nationwide
data/fill_lots.json lists parcels shown at full outline as if their building were removed: 425, 363 and 353 Nationwide, 262-280 Hanover. Add parcel numbers there to fill more. Buildings standing on the lot being tested are hidden in 3D (`on` in buildings.geojson).

### LiDAR test, Dec 24, 2026 (not on the map yet)
scripts/lidar_buildings.py splits buildings into height sections from USGS 3DEP LiDAR (OH_StatewideP3_5_B21, flown Feb to Dec 2022). Tested on tile BS18270715 (Broad and High): 17 buildings became 118 sections. Buildings where LiDAR and county heights differ by over 30 ft stay on county data. docs/lidar_tiles_downtown.txt lists the 108 tiles for the whole map, about 3 GB.

## v0.13 (Dec 24, 2026) Real shapes for tall buildings
114 of the 131 map buildings 100 ft and up now show setbacks, podiums and tapered tops from LiDAR (1,005 sections). The rest stay simple boxes: 12 footprints where LiDAR and county heights differ by over 30 ft, 2 with no clean match on the map (2735, 2848), others not processed. buildings.geojson went from 1.3 to 1.9 MB (224 to 319 KB compressed).
Rerun: download the tiles from tile_urls() (47 tiles, 1.3 GB), run scripts/lidar_buildings.py (about 13 min), then scripts/merge_lidar.py once on the simple footprints (from commit b3025d6).
To check: footprint 3708 (near Nationwide and High) is 639 ft in county data, 485 ft in LiDAR.

## v0.14 (Dec 24, 2026) Nationwide block fixed, outside buildings removed
- County footprint 3708 is a 36-acre outline covering many separate buildings (Nationwide towers to the convention center), all drawn at 639 ft. It is now split by LiDAR into 133 sections, tallest 489 ft, with streets left open (BLOCKS in lidar_buildings.py). Buildings within 300 ft of it also get LiDAR shapes at any height (AROUND).
- scripts/trim_buildings.py keeps only buildings inside the outline around all lots plus 200 ft: 1,016 of 3,917. No lots changed. buildings.geojson is 1.0 MB (171 KB compressed).
- Order: simple footprints (commit b3025d6), trim_buildings.py, lidar_buildings.py, merge_lidar.py. "No match" lines from the merge are mostly trimmed buildings.
- Footprint 3520 (39.97189, -83.00433, beside North Market) stays at the county's 314 ft: likely the Merchant Building, started after the 2022 flight.

## v0.15 (Dec 24, 2026)
Owner request: combined sites can hold up to 10 lots (was 7). MAX_LOTS in index.html.

## v0.16 (Dec 24, 2026)
Owner request: existing buildings on the 2D map and in add-lots mode are solid gray shapes (same gray as 3D), drawn under the lots, instead of outlines.

## v0.17 (Dec 24, 2026)
Owner request: removed Thurber Park (parcel VNP-PARK, 0.69 ac) from the sites. REMOVE in build_lots.py; the raw file is unchanged. 1,006 pieces.

## v0.18 (Dec 24, 2026) Parks and river
Parks and water from OpenStreetMap (owner's QuickOSM exports in raw/) as the bottom layer, in 2D and 3D, with a Layers checkbox (on by default), dark-mode colors and the required credit. scripts/build_land.py makes data/land.geojson. Confluence Park comes from the county parcel. Bridges are not drawn.
The export has a gap in the Scioto south of downtown; build_land.py joins the ends with a straight piece (approximate).

## v0.19 (Dec 24, 2026)
Owner request: Existing buildings layer is on when the map opens.

## v0.20 (Dec 24, 2026) Map stays near downtown
Owner request: people could drag or zoom far past the lots. Zoom-out now stops at about the full map (closer in 3D) and dragging is held to the lots area; see hold() and limit() in index.html. Limits come from the lots' extent, so they work for any city. Max tilt 62 degrees (was 70).

## v0.21 (Dec 25, 2026) Street names, bridges and highways
Street names from OpenStreetMap (owner's QuickOSM highway export, trimmed copy in raw/), shown by importance as you zoom: main, mid, side streets, alleys; 3D shows main and mid only. River bridges are drawn over the water. Highways (I-70, I-71, I-670, SR-315) are light lines with number badges. One Layers checkbox, on by default. Names are drawn as small pictures (nameImage in index.html) so no map font files are needed. scripts/build_streets.py makes data/streets.geojson; run it after build_land.py.

### v0.21.1
Owner request: highway lines switch on and off with parks and water; street and highway names keep their own checkbox.

## v0.22 (Dec 25, 2026) Greener river banks
Owner request: fill the white space along the river. Open ground up to 330 ft from the water, and gaps between riverside parks, is now green (about 57 acres, marked b=1 in land.geojson, not official parks; noted in About). It stops at streets, buildings and lots. Riverfront parks just south, Scioto Audubon and Dodge, are included too. BANK in build_land.py sets the depth.

## v0.23 (Dec 25, 2026) Railroads
Active tracks from OpenStreetMap (owner's QuickOSM railway=rail export, trimmed copy in raw/) drawn as thin lines with ties, on the same switch as parks, water and highways. Tracks within 48 ft of another are thinned to one line and tunnels are left out (SIDE in build_streets.py), so the number of tracks shown is not the real count.

## v0.24 (Dec 25, 2026) Homepage and About copy, efficiency 72.5%
- Owner's UX notes: name is PROJECT: Sandbox; Features and "What you can do" buttons removed; new welcome and feature text; builder name and link added.
- Homepage preview is a real small map with every layer (drag on a computer, click or tap opens the map). Base layers are shared with the main map (baseLayers, nameLayers, theme).
- About rewritten with the owner's text. LiDAR credited to USGS 3DEP in About, the footer and the map credit. Removed the line saying a floor-area limit had not been ruled out: the owner read Chapter 3359 and found none.
- Efficiency 82.5% to 72.5% (owner, midpoint of 70% to 75%). Average apartment follows: 1,000 x 72.5% = 725 sf, and starting rent 1,760 x 12 / 725 = $29.13. Default yearly rent stays the same ($21.12 per sf of building).

## v0.25 (Dec 25, 2026) Map page notes
- 2D/3D button beside the name, for the whole map and for a site (dim, showBuildings and flip in index.html). Street names now sit behind 3D buildings, and 3D buildings are fully solid.
- Hide nearby buildings leaves flat gray footprints. About closes with an x.
- "For the whole parcel" notes show only when part of a parcel is shown, marked with an asterisk.
- Combined sites: the box is turned so every lot gets some building (seen on the four Nordecke Dr lots by the Crew stadium, where the west lots stayed empty at 70%).
- scripts/skybridges.py lifts 9 skybridges off the street (base height `b`), starting with S 6th St south of State St. Run it after merge_lidar.py and build_streets.py.
- Railroads: loose ends are cut back to the nearest junction, spurs left out, short tunnels included so lines join.
- Phones: the panel drags down to a small tab, back up, or to nearly full height; tapping the handle shrinks or restores it.

### v0.25.1
Owner request: railroads put back as they were in v0.24 (the v0.25 trimming of dead ends, spurs and tunnels is undone).

### v0.25.2
Owner request: removed two rail branches only: the tail across the river by the Crew stadium, and the Fort Hayes branch (CUT in build_streets.py).

### v0.26
Owner map notes 2.
- Lawns, planted ground and fields around buildings, read from how brightly grass reflects the USGS LiDAR laser (scripts/lidar_grids.py, then scripts/build_ground.py; k=park, b=2 in land.geojson). They are grass on the ground on March 4, 2022 (flight date in the LiDAR), not official parks.
- Both stadium fields filled: Huntington Park, and the open middle of the Crew stadium.
- Simple road shapes (k=rd) with approximate widths from OpenStreetMap lane counts, running past the lots.
- Two buildings the county file lacks, shapes and heights from LiDAR: National Veterans Memorial and Museum, and the Abbott warehouse on N Fifth St (scripts/missing_buildings.py --add, run after merge_lidar.py).
- LiDAR also shows buildings on 501 W Broad, 550 W Broad, 397 W Broad, 260 Naghten, 551 W Town, 340 E Fulton and 225 N Sixth. The county file has none there, so they were likely torn down after March 2022. Not added. 40 N Grubb St is uncertain and not added.

### v0.27
Owner map notes 3.
- Flat gray buildings outside the lots area, fading out at the edge of the county export (data/flat.geojson, scripts/build_flat.py: run last, after any change to buildings.geojson). On the Existing buildings switch, flat in 3D too, not clickable. Fort Hayes rail branch put back; the tail by the Crew stadium stays cut.
- 2D buildings use one clean outline each, so LiDAR roof sections no longer show white slivers.
- 3D can pan about 1,300 ft further south.
- Municipal Court and Hall of Justice (footprint 1563) switched from a 333 ft county block to LiDAR sections (270 ft and lower).
- "Building" replaces "box"; brand purple #8c0b5b for the test building and sliders (--site3 is darker because 3D lighting brightens it).
- Home button; the title is no longer clickable. Owner moved to the end of the site facts, and shown in search only when the search is for an owner.
- Zoning is one line for Downtown District sites; details moved to About. Addresses show Blvd, Ave and Aly.

### v0.27.1
Home button moved to the right of the title.

### v0.27.2
Owner request: I-70 / I-71 split at the southeast corner filled in as one solid roadway with ramps (k=hf), and the land between the roads shaded green (k=park, b=3). The 2022 LiDAR reads that land as brighter than pavement but duller than lawns, so the green is partly a visual choice. scripts/fill_highway.py, run after build_streets.py and build_ground.py.

### v0.27.3
Owner request: no grass in the interchange, road only. The green from v0.27.2 is removed.

### v0.27.4
Owner request: the southeast highway corner is back to how it was in v0.27.1 (thin highway lines). Do not fill it in again without asking.

### v0.27.5
Owner request: no grass in the highways. scripts/clear_highway_green.py (run after build_land.py and build_ground.py) removes about 25 acres of shaded green between lanes, in ramps and on verges. Official parks unchanged.

### v0.28
North arrow (click for true north), then zoom, then info at the bottom right; scale bar in feet at the bottom left; both ride above the phone panel. Lot count line removed. Homepage map has a black outline.

### v0.29
- New homepage (owner picked Layout B): 3D city picture, outlined title card, three features. Instrument Serif and Instrument Sans; cream #fffdfa, black #282727, dark red #a32c20. Same in dark mode.
- The picture (img/home-3d.jpg, plus a small copy for phones) is a still of the map and opens the map when clicked. It replaces the live preview map. Retake it when the map's look changes.
- Test building and sliders are red again (#c8102e), owner request.

### v0.29.1
Homepage title card smaller and lower.

### v0.30
Map page redesign: owner picked the title bar from mockup 3 and the side sheet from mockup 2.
- Computers: title, Home, search, 2D/3D and About across the top; side sheet with Pick a site and the layers list, or the open site. Layers moves behind a button while a site is open (place() moves the search box and layers list).
- Phones: title bar on top, 2D/3D and Layers on the map, search in the bottom sheet.
- Same fonts, black lines, cream and dark red as the homepage; About window restyled. One light look for the whole site (dark mode removed).
- Phone panel has opacity .999 on purpose: fully solid, some browsers left a blank strip at the top of the map.

### v0.31
Homepage picture is now a live 3D map (owner request). Drag to move, right-drag to turn, click a red lot to open its site. The still picture shows first and stays as the backup. The mouse wheel scrolls the page and never zooms the map; touch screens need two fingers to move it, so one finger still scrolls. The map is removed when people leave the homepage (startLive / stopLive).

## v0.32 (Dec 25, 2026) Apartment mix, parking floors, new unit math
- New sliders on each site: parking or retail floors (starts at 0) and an apartment mix bar (studio, 1, 2 and 3 bed; starts at 40/40/15/5). The mix carries over from site to site, like the rent.
- Housing space is now 75% of the housing floors (owner; was 72.5%). Apartments = housing space / average size from the mix. Sizes are RentCafe Columbus averages: 419, 683, 1,009 and 1,273 sf, so the starting average is 656 sf (was 725).
- Starting rent is $32.20 per sf a year ($1,760 x 12 / 656; was $29.13). Same rent per sf for every type.
- Checked against Topiary Park Crossing (owner's example): 98 apartments in 85,000 sf, the math gives 97.
- Settings live in data/assumptions.json (efficiency, units). About text and sources updated. Three new checks in scripts/test_page.py.

### v0.32.1
One name per owner (owner request: Capital Square Ltd and Capitol Square Ltd are the same). `scripts/owner_names.py` holds the list of joined names; run it after build_lots.py. 349 owner names became 309, on 204 lots, mostly Columbus State (its former name was Columbus Technical Institute). Joined names share a mailing address, except where the name itself is clear (City of Columbus, Franklin County Commissioners, and Mt Olivet Baptist Church, which uses 428 and 429 E Rich St); separate companies at one address stay separate. The county's spelling is kept in OWNER_COUNTY and still works in search. Lot shapes, sizes and links did not change.

## v0.33 (Dec 25, 2026) Building shapes and lower building sizes
- Owner said building sizes looked too high. Checked: Topiary Park Crossing's lot (31,432 sf, 5 floors) gave 110,000 sf against a real 85,000. 251 downtown buildings over 40 ft fill 84% of a solid box on their footprint, 64% at 130 ft and up (2022 LiDAR).
- New math: open land x share x 84% x floors, with floors above the 8th counted as half size (`shape` in data/assumptions.json, `eqFloors()`). Share of lot built on starts at 65% (was 70%), fitted to Topiary Park Crossing: now 86,000 sf. From 9 to 12 floors the result may run a little low.
- "Customize building" drop-down (owner request): building shape (Courtyard, Tower, Stepped) and the apartment mix. Both choices and the open drop-down carry over between sites. Parking or retail floors stay outside it.
- `massing()` replaced `footprint()`: draws the building as stacked parts with the same floor area in every shape. Lots under 6,000 sf, or where the building would be under 50 ft deep or 60 ft long, stay a simple box (806 of 1,006 lots at the starting settings).
- Tested on every lot x 3 shapes x 8 heights x 3 shares x 2 directions (144,864 cases): drawn floor area is within 3% of the number shown. Move building now also works at 100% share.

### v0.33.1 (Dec 27, 2026)
Removed the "Parking or retail floors" slider (owner request). Every floor now counts as housing; About says so. At the old setting of "None" the numbers are the same.

### v0.33.2 (Dec 27, 2026)
Stepped shape replaced by a plain box, now the default (owner request). Order: Box, Courtyard, Tower. The box goes straight up and spreads the same floor area evenly over all floors, so it still matches the building size shown. Small or narrow lots use the same box.

### v0.33.3 (Dec 27, 2026)
Removed notes from the site menu that repeat About (owner request): rent is before vacancy and expenses, size test, cutouts and smaller upper floors, ZIP 43215 rent basis. "Not an approved design" and "new buildings often rent for more" were dropped entirely; the owner finds them self-explanatory. Warnings that apply to one lot stay (zoning edge or outside Downtown, very small piece, too small for one apartment).

### v0.33.4 (Dec 27, 2026)
"Back to map" turns from dark red to black on hover, like the homepage links (owner request).

### v0.33.5 (Dec 27, 2026)
Removed the "Drag the city to look around" line on the homepage, and its phone version (owner request).

### v0.33.6 (Dec 27, 2026)
Removed "Set the height and watch the size and rent change." from the homepage. Centered the A beside Street and highway names in Layers (an invalid font rule was being ignored). Owner requests.

### v0.33.7 (Dec 27, 2026)
- South side highway labels (owner request): where I-70 and I-71 share the road only "I-70 / I-71" shows, centered between the two directions. The single labels start where the roads split. Done in build_streets.py; only label lines changed.
- "Hide nearby buildings" moved from the site menu to the top left of the map ("Hide buildings" on phones). It shows only in the 3D site view with the buildings layer on. Spot suggested by Claude; owner was not sure where it should go.

### v0.33.8 (Dec 27, 2026)
Small-lot note under the building shapes now reads "This lot is too small for customization." (owner wording).

### v0.33.9 (Dec 27, 2026)
Link preview for LinkedIn, texts and similar (owner request): title, one line and img/share.jpg (1200 x 630). Works once it is on the public site, since the picture address points there. Every link shows the same preview, because the part after # is never sent to the site that builds the preview.

## v0.34 (Dec 27, 2026) Share button and tab icon
- Share button in the site panel (owner approved the mockup). The dialog shows a picture of the building, its numbers, a link and, on phones that support it, the phone's own share menu. Links always point to the public site.
- "Include my building settings" adds floors, share, rent, shape, mix and side to the link: `#p-<parcel>&floors=5&share=65&rent=32.2&shape=court&mix=40,80,95&side=0`. Odd values are ignored or pulled into range. A link with settings shows "Someone shared this building with you" and "Start fresh".
- Browser tab icon: an original sandcastle (img/icon.svg, img/icon-180.png for phones). The owner asked for a Minecraft-style sand block; drew an original one instead.

### v0.34.1 (Dec 27, 2026)
Tab icon is now an original sand cube with smooth, wavy layers (owner request), in place of the sandcastle. Phone home screens show it on dark red.

### v0.34.2 (Dec 27, 2026)
Phones: smaller buttons on the map (owner request). 2D/3D, Layers and Hide buildings went from 50 to 36 px tall, zoom and north from 40 to 34 px wide, with thinner borders; the top row has a larger invisible tap area. Computer sizes unchanged. Also fixed the Share button's top edge being cut off on phones.

### v0.34.3 (Dec 27, 2026)
Short phone windows (for example the preview inside the Claude app, about 450 px tall): opening a site stayed zoomed out at 5000 ft to 1 mile and the menu covered most of the map. Older bug, also in v0.34.1; not caused by the smaller buttons. The room kept around a fitted lot now scales with the map that is left above the menu, and the menu leaves about 260 px for the map. New check in test_page.py.

### v0.34.4 (Dec 27, 2026)
The menu could still cover the site after v0.34.3 (owner report). fitBounds ignores the 3D tilt, so sites landed too low. fitLot() now places the lot at a set spot on the tilted map, a little below the middle of the open area. The lot is placed again when the menu or the window changes size, until the visitor moves the map. A menu height set by dragging is dropped when the window height changes by 70 px or more. Tested: 5 lots x 6 window sizes, menu up and down, window shrinking. Only miss: windows about 340 px tall.

### v0.34.5 (Dec 27, 2026)
Smoother zoom when a site opens (owner report). The keep-in-view step from v0.34.4 restarted the zoom about 0.3 seconds in; now it waits for a move to finish and only acts if the open map area really changed. Gentler start and stop, 1.1 seconds. The map draws at 2x sharpness at most, which is lighter for phones with 3x screens.

## v0.35 (Dec 27, 2026) Box is the true maximum
Owner noticed that 100% share did not fill the lot, and asked for the plain box to show the absolute maximum. Box = open land x share x floors, with every floor full. Courtyard and Tower are unchanged (84%, half size above the 8th floor) and still match each other. Small or narrow lots always use the box, so their numbers are the maximum too. Share still starts at 65%, so starting sizes went up about 19% (111 E Town St, 5 floors: 102,000 sf and 116 apartments; Courtyard 86,000 and 98). `massing()` now returns the floor area, so picture and number come from the same place. Checked on 144,864 cases.

### v0.35.1 (Dec 27, 2026)
Removed the note under the building shapes and "not what a real building would usually reach" in About (owner: buildings are built to the lot edge all the time). The small-lot note stays.

### v0.35.2 (Dec 27, 2026)
"Add lots" and "Move building" moved from the bottom of the site menu to the top, above "Same owner" (owner request: too far down on phones). Same on computers; the bar pinned to the bottom is gone. "Move building" is grayed out when the box fills the whole lot, since there is nowhere to move it.

### v0.35.3 (Dec 27, 2026)
Housekeeping (owner request). README rewritten. Browsers without 3D graphics, or where the map library does not load, now get a message on the homepage in place of a button that did nothing. Added "Data Provided by Zillow Group" to About, which Zillow's terms ask for wherever its aggregate data is shown. The old branches box-all-sites, combine-lots and rent-slider can be deleted by the owner on GitHub; every commit in them is already in main.

## v0.36 (Dec 27, 2026) Rent by apartment type
Owner noticed that the apartment mix did not change the rent. Each type now has its own starting rent, from Zillow Rental Manager for ZIP 43215 (updated Dec 25, 2026): studio $1,119, one-bedroom $1,500, two-bedroom $2,253, three-bedroom $2,330. Average rent per sf = 12 x (share x rent) / (share x size), so it follows the mix: $27.48 at the starting mix, $32.05 all studios, $21.96 all three-bedrooms. The rent slider moves all four together (LEVEL). Rents show under each type.
The start was $32.20 before. That divided the overall average rent ($1,760, all sizes) by this mix's small average apartment (656 sf), which read too high. Zillow does not say which property types its by-bedroom figures cover. Sizes are still citywide (RentCafe).

### v0.36.1 (Dec 27, 2026)
State Auto (518 E Broad St, footprint 2934): the county draws the tower and the parking garage as one outline at 322 ft (owner report). Split by LiDAR into 9 parts: garage 42 ft, connecting parts 55 to 71 ft, tower 262 to 287 ft. Redrew home-3d.jpg, home-3d-small.jpg and share.jpg, which showed the old block.
A scan found 15 other buildings drawn well above the 2022 LiDAR. Some were built after the flight, so each needs a look before changing: centers 39.97188,-83.00433 (314 ft, likely the Merchant Building, keep); 39.96394,-83.00045 (258); 39.96472,-83.00063 (261); 39.96153,-82.99149 (107); 39.96305,-82.99029 (128); 39.96751,-83.01843 (90); 39.96245,-82.99486 (180); 39.96213,-82.9877 (64); 39.96877,-83.01146 (98); 39.96819,-83.01844 (73); 39.96325,-82.98729 (115); 39.96113,-82.98416 (76); 39.95948,-83.01468 (64); 39.95652,-83.01178 (54); 39.96725,-82.99405 (47).

### v0.36.2 (Dec 27, 2026)
Added two parking lots on W Mound St at Civic Center Dr (owner request): 0.37 acre on the corner and 0.33 acre by S Second St. They were missing because the Franklin County Auditor has no tax parcel there, and they are not in its right-of-way layer either. Outlines come from the county's lot lines (raw/added_lots.geojson, read by build_lots.py). Owner, parcel number, sale and land value show as not on record. 1,008 lots now; the other 1,006 did not change.

### v0.36.3 (Dec 27, 2026)
Building heights (owner request). Compared the 15 buildings from v0.36.1 with an aerial photo dated March 24, 2026 (Esri World Imagery, Nearmap), then scanned smaller buildings too. 21 changed: 20 through lidar_buildings.py, split_mixed.py and merge_lidar.py, and footprint 2695 (matched 66%, so its height was set by hand to 22 ft in buildings.geojson). Largest: North Market 314 to 34 ft (3520; the v0.36.1 note calling it the Merchant Building was wrong), two on N High St 258 and 261 to 107 and 147 ft at most (2975, 3029).
Kept on county height because they were built after the 2022 flight: 2790, 3248, 3328, and the new parts of 2735 and 2848. Six small buildings with bare ground in the 2022 scan were also kept.
Not in the county footprints, so not on the map: the Merchant tower beside North Market. Building at 39.95488,-82.99608 (360 S Third St at E Mound St) is gone in the 2026 photo; still drawn, 13 ft.
Removed "Neighborhood overlay, coming" from Layers. Redrew home-3d.jpg, home-3d-small.jpg, share.jpg.

### v0.36.4 (Dec 28, 2026)
Removed the "Parking rules" row (Zone A / Zone B) from the site details (owner request). The PZ field stays in lots.geojson, unused.

### v0.36.5 (Dec 28, 2026)
Parcel numbers in the site details link to the Franklin County Auditor page for that parcel, in a new tab (owner request). Format is the auditor's own permalink: digits only plus 00. The two added lots without a county record have no link. A new city needs its own link format in parcelLink().
