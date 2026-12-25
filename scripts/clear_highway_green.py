"""Owner request: no grass in the highways. Removes shaded green (b=1 river bank, b=2 lawns) between lanes, inside ramps and on the shoulders. Official parks are kept.
Run after build_land.py and build_ground.py; safe to run again."""
import json,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
SHOULDER,GAP=95,170   # ft of verge beside a highway line that counts as highway; land between lanes and ramps up to twice GAP wide counts too
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
H=[tf(shape(f['geometry']),t) for f in json.load(open('raw/osm_streets_2026-12-25.geojson'))['features'] if f['properties']['highway'] in('motorway','motorway_link')]
u=shapely.union_all(H); zone=shapely.union_all([u.buffer(SHOULDER),u.buffer(GAP).buffer(-GAP)])
bld=shapely.union_all([tf(shape(f['geometry']).buffer(0),t) for f in json.load(open('data/flat.geojson'))['features'] if 'o' not in f['properties']])
LOOP=tf(shapely.Point(-82.98203,39.95822),t).buffer(330)   # ramp loop south of E Main St by I-71
STRIP=tf(shapely.box(-82.9856,39.9678,-82.9838,39.9718),t)   # strip between the Columbus State lots and I-71
def verge(q,bank): return not bank and ((q.distance(u)<260 and q.distance(bld)>30) or q.intersection(LOOP).area>.1*q.area)   # strips that sit by the highway and belong to no building
D=json.load(open('data/land.geojson')); out=[]; gone=0; n=0
for f in D['features']:
    if f['properties'].get('b') not in (1,2): out.append(f); continue
    g=tf(shape(f['geometry']).buffer(0),t)
    if not g.intersects(zone) and not verge(g,f['properties']['b']==1) and not g.intersects(STRIP): out.append(f); continue
    g_=g.difference(STRIP) if f['properties']['b']==2 else g; k=g_.difference(zone); k=k.buffer(-6).buffer(6) if g.intersection(zone).area<.6*g.area else shapely.Polygon(); n+=1; gone+=g.area
    for q in getattr(k,'geoms',[k]):
        if q.geom_type=='Polygon' and q.area>1300 and not verge(q,f['properties']['b']==1): gone-=q.area; out.append({'type':'Feature','properties':f['properties'],'geometry':mapping(shapely.set_precision(tf(q,b),1e-6))})
D['features']=out; json.dump(D,open('data/land.geojson','w'),separators=(',',':')); print('patches touched',n,'acres removed',round(gone/43560,1))
