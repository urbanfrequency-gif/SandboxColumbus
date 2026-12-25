"""Builds data/flat.geojson, the flat gray buildings seen from above. Run last, after every change to data/buildings.geojson.
- Inside the lots area: one clean outline per building, with the LiDAR roof sections joined so no thin white lines show between them.
- Outside it: county footprints for context only, always flat. `o` is their opacity, fading to nothing at the edge of the county export.
Usage: python3 scripts/build_flat.py"""
import json,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
CLOSE,HOLE,FADE=2,500,1050   # gap closed on each side ft; courtyards smaller than this are filled sf; fade distance ft
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p))['features']; parts=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon']
def rnd(m): return {'type':'Polygon','coordinates':[[[round(x,6),round(y,6)] for x,y in r] for r in m['coordinates']]}
IN=[tf(shape(f['geometry']).buffer(0),t) for f in load('data/buildings.geojson')]; u=shapely.union_all(IN)
c=u.buffer(CLOSE,join_style=2).buffer(-CLOSE,join_style=2); out=[]
for q in parts(c):
    q=shapely.Polygon(q.exterior,[r for r in q.interiors if shapely.Polygon(r).area>=HOLE])
    if q.area>60: out.append(({},q.simplify(1)))
R=[shape(f['geometry']).buffer(0) for f in load('raw/building_footprints_v1.geojson')]; e=shapely.total_bounds(R); n=0; tree=shapely.STRtree(IN)
for g in R:
    if g.area<350 or any(IN[i].intersection(g).area>.02*g.area for i in tree.query(g)): continue
    p=g.centroid; d=min(p.x-e[0],e[2]-p.x,p.y-e[1],e[3]-p.y); o=round(max(0,min(1,d/FADE))**1.1,2)
    if o<.04: continue
    n+=1; out+=[({'o':o},q) for q in parts(g.simplify(3))]
json.dump({'type':'FeatureCollection','features':[{'type':'Feature','properties':p,'geometry':rnd(mapping(shapely.set_precision(tf(g,b),1e-6)))} for p,g in out for g in parts(g)]},open('data/flat.geojson','w'),separators=(',',':'))
print('inside outlines',len(out)-n,'outside',n)
