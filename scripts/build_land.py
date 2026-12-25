"""Builds data/land.geojson: parks (k=park) and water (k=water), the bottom layer of the map.
Green marked b=1 is river bank filled in for looks (owner request), not an official park.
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
W=[]
for f in load('raw/osm_water_2026-12-24.geojson'):
    p=f['properties']
    if p['natural']=='water': W.append(('water',None,ft(f).intersection(hull.buffer(9000) if p['water']=='river' else near)))
# the export has a short gap in the Scioto south of downtown (outside the lots area); join the two ends with a straight piece
GAP=[(-83.0061024,39.9415281),(-83.0056465,39.9427003),(-83.0009243,39.9417618),(-83.0014181,39.9403691)]
W.append(('water',None,tf(shapely.Polygon(GAP),t).buffer(3)))
river=shapely.union_all([g for k,n,g in W if g.area>200000])
# parks inside the lots area, plus parks on the river just outside it
G=[('park',n,g) for n,g in P if near.contains(g.centroid) or (g.distance(river)<60 and g.distance(hull)<4000)]+W
# river banks: open ground up to BANK ft from the water, and gaps between riverside parks, stopping at streets, lots and buildings
BANK=330
parks=shapely.union_all([g for k,n,g in G if k=='park']); side=shapely.union_all([g for k,n,g in G if k=='park' and g.distance(river)<150])
lots=shapely.union_all([ft(f) for f in load('data/lots.geojson')]); bld=shapely.union_all([ft(f).buffer(6) for f in load('data/buildings.geojson')])
WIDE={'motorway':45,'motorway_link':25,'primary':36,'secondary':34,'tertiary':30,'unclassified':24,'residential':24,'living_street':20}
roads=shapely.union_all([tf(shape(f['geometry']),t).buffer(WIDE[f['properties']['highway']]) for f in load('raw/osm_streets_2026-12-25.geojson') if f['properties']['highway'] in WIDE])
fill=shapely.union_all([river.buffer(BANK),shapely.union_all([side,river]).buffer(170).buffer(-170)]).intersection(near.buffer(300))
fill=fill.difference(shapely.union_all([river,parks,lots.buffer(8),bld,roads]))
fill=shapely.union_all([fill.buffer(-9).buffer(9)])   # drop slivers
bank=[q.buffer(4) for q in getattr(fill,'geoms',[fill]) if q.area>2500 and q.distance(shapely.union_all([river,side]))<30]
bank=shapely.union_all(bank).difference(river); print('bank fill acres',round(bank.area/43560,1),'parks',round(parks.area/43560,1))
G+=[('bank',None,q) for q in getattr(bank,'geoms',[bank])]
out=[]
for k,n,g in G:
    if g.is_empty: continue
    p={'k':'park','b':1} if k=='bank' else {'k':k}; n and p.update(n=n)
    out.append({'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g.simplify(1.5),b),1e-6))})
json.dump({'type':'FeatureCollection','features':out},open('data/land.geojson','w'),separators=(',',':'))
print({k:sum(f['properties']['k']==k for f in out) for k in ('park','water')})
