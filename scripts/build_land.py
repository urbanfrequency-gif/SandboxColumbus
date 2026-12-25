"""Builds data/land.geojson: parks (k=park) and water (k=water), the bottom layer of the map.
Source: OpenStreetMap (ODbL, credit required), exported with QuickOSM in QGIS: leisure=park and natural=water.
Parks and ponds are kept inside the outline around all lots plus 200 ft; rivers run 9,000 ft past it so they leave the screen."""
import json,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p))['features']; ft=lambda f:tf(shape(f['geometry']).buffer(0),t)
hull=shapely.union_all([ft(f) for f in load('data/lots.geojson')]).convex_hull; near=hull.buffer(200)
CONFLUENCE='010-050036'   # Confluence Park is not in the OpenStreetMap export, so its shape comes from the county parcel
P=[(f['properties']['name'],ft(f)) for f in load('raw/osm_parks_2026-12-24.geojson')]
P+=[('Confluence Park',ft(f)) for f in load('raw/developable_land_full_data_v1.geojson') if f['properties']['PARCELID']==CONFLUENCE]
G=[('park',n,g) for n,g in P if near.contains(g.centroid)]
for f in load('raw/osm_water_2026-12-24.geojson'):
    p=f['properties']
    if p['natural']=='water': G.append(('water',None,ft(f).intersection(hull.buffer(9000) if p['water']=='river' else near)))
# the export has a short gap in the Scioto south of downtown (outside the lots area); join the two ends with a straight piece
GAP=[(-83.0061024,39.9415281),(-83.0056465,39.9427003),(-83.0009243,39.9417618),(-83.0014181,39.9403691)]
G.append(('water',None,tf(shapely.Polygon(GAP),t).buffer(3)))
out=[]
for k,n,g in G:
    if g.is_empty: continue
    p={'k':k}; n and p.update(n=n)
    out.append({'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g.simplify(1.5),b),1e-6))})
json.dump({'type':'FeatureCollection','features':out},open('data/land.geojson','w'),separators=(',',':'))
print({k:sum(f['properties']['k']==k for f in out) for k in ('park','water')})
