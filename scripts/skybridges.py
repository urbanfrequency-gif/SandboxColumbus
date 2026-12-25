"""Lifts skybridges off the ground: narrow parts of buildings that cross a street get a base height `b` (meters), so the street stays open below.
Usage: python3 scripts/skybridges.py   (after merge_lidar.py and build_streets.py; safe to run again)"""
import json,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
NARROW,CLEAR,TALL=42,4.6,16   # widest skybridge ft; usual clearance over the street in meters; anything with a higher roof (m) is a building, not a bridge
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
S=[(f['properties']['n'],tf(shape(f['geometry']),t)) for f in json.load(open('data/streets.geojson'))['features'] if f['properties']['k']=='st' and f['properties']['r']<4]
T=shapely.STRtree([g for _,g in S]); W='data/buildings.geojson'; d=json.load(open(W)); out=[]; n=[]
for f in d['features']:
    p=f['properties']; g=tf(shape(f['geometry']).buffer(0),t); hit=[S[i] for i in T.query(g) if S[i][1].intersection(g).length>3]
    if not hit or 'b' in p or not 4.5<=p['h']<=TALL: out.append(f); continue
    limbs=g.difference(g.buffer(-NARROW/2,join_style=2).buffer(NARROW/2+.5,join_style=2))
    br=[q for q in getattr(limbs,'geoms',[limbs]) if q.geom_type=='Polygon' and q.area>60 and any(l.intersection(q).length>3 for _,l in hit)]
    if not br: out.append(f); continue
    lift=shapely.union_all(br); rest=g.difference(lift.buffer(.01))
    base=round(max(p['h']*.45,min(CLEAR,p['h']-2.5)) if p['h']<9 else max(CLEAR,p['h']-4.5),1)
    n.append((hit[0][0],round(lift.area),p['h'],base,[round(v,5) for v in tf(lift.centroid,b).coords[0]]))
    for q,extra in ((rest,{}),(lift,{'b':base})):
        for e in getattr(q,'geoms',[q]):
            if e.geom_type=='Polygon' and e.area>20: out.append({'type':'Feature','properties':{**p,**extra},'geometry':mapping(shapely.set_precision(tf(e,b),1e-6))})
d['features']=out; json.dump(d,open(W,'w'),separators=(',',':')); print('skybridges lifted',len(n)); [print(x) for x in n]
