"""Owner request: fills in the I-70 / I-71 split at the southeast corner, which was thin separate lines with blank space between.
Adds one solid roadway with its ramps (k=hf) to data/streets.geojson. Land between the roads stays blank (owner request).
Run after build_streets.py; safe to run again. Usage: python3 scripts/fill_highway.py"""
import json,sys,glob,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p)); parts=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon']
BOX=shapely.union_all([shapely.box(1831000,711000,1835600,714700),shapely.box(1835500,709000,1842300,713600)])   # the corner in state plane feet, then I-70 east until it leaves the view
R=load('raw/osm_streets_2026-12-25.geojson')['features']; H=[]
for f in R:
    p=f['properties']; h=p['highway']; g=tf(shape(f['geometry']),t).intersection(BOX.buffer(300))
    if g.is_empty: continue
    n=int(p.get('lanes') or 2)
    if h=='motorway': H.append(g.buffer(n*6+10,cap_style=2))
    elif h=='motorway_link': H.append(g.buffer(n*6+5,cap_style=2))
u=shapely.union_all(H).buffer(2); road=u.buffer(28).buffer(-28).intersection(BOX); road=shapely.union_all([q for q in parts(road) if q.area>8000]).simplify(2)
S=load('data/streets.geojson'); S['features']=[f for f in S['features'] if f['properties']['k']!='hf']
out=lambda p,g:{'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g,b),1e-6))}
S['features']+=[out({'k':'hf'},q) for q in parts(road)]
json.dump(S,open('data/streets.geojson','w'),separators=(',',':'))
print('roadway acres',round(road.area/43560,1))
