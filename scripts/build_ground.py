"""Finds lawns, planted ground and sports fields around buildings from USGS LiDAR, and adds them to data/land.geojson (k=park, b=2). Run after build_land.py.
Grass reflects the laser much more strongly than asphalt, concrete or roofs, so bright ground = green. No aerial photo or guesswork.
Usage: python3 scripts/build_ground.py <folder of .npz grids from lidar_grids.py>
Left out: lots on the map (they are the open land), streets, buildings, water, parks already drawn, and patches under MINA sq ft."""
import sys,json,glob,re,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
from scipy import ndimage as nd
from rasterio import features,transform as rt
BRIGHT,MINA,C=2350,1300,2.5   # laser brightness that means grass; smallest patch sf; grid ft
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p))['features']; ft=lambda f:tf(shape(f['geometry']).buffer(0),t)
WIDE={'motorway':30,'motorway_link':14,'primary':26,'secondary':24,'tertiary':20,'unclassified':14,'residential':13,'living_street':12}
L=json.load(open('data/land.geojson')); L['features']=[f for f in L['features'] if f['properties'].get('b')!=2]
lots=[ft(f) for f in load('data/lots.geojson')]; hull=shapely.union_all(lots).convex_hull.buffer(200)
roads=[tf(shape(f['geometry']),t).buffer(WIDE[f['properties']['highway']]) for f in load('raw/osm_streets_2026-12-25.geojson') if f['properties']['highway'] in WIDE]
cut=shapely.union_all([*[g.buffer(3) for g in lots],*[ft(f) for f in load('data/buildings.geojson')],*[ft(f) for f in L['features']],*[r for r in roads if r.intersects(hull)]])
B=[np.floor(v/1250)*1250 for v in hull.bounds[:2]]+[np.ceil(v/1250)*1250 for v in hull.bounds[2:]]
W,H=int((B[2]-B[0])/C),int((B[3]-B[1])/C); I=np.zeros((H,W),'f4'); N=np.zeros((H,W),'i4')
for f in glob.glob(sys.argv[1]+'/BS*.npz'):
    d=np.load(f); i,j=int((float(d['x0'])-B[0])/C),int((float(d['y0'])-B[1])/C)
    if 0<=i<W and 0<=j<H: I[j:j+500,i:i+500]=d['I']; N[j:j+500,i:i+500]=d['cnt']
# brightness averaged over about 12 ft, counting only cells with ground hits, so tree shade and paint stripes even out
w=(N>0).astype('f4'); s=nd.gaussian_filter(I*w,1.6)/np.maximum(nd.gaussian_filter(w,1.6),1e-3); have=nd.gaussian_filter(w,1.6)>.25
m=(s>BRIGHT)&have; m=nd.binary_opening(nd.binary_closing(m,iterations=3),np.ones((5,5)))
T=rt.Affine(C,0,B[0],0,C,B[1]); P=[shape(s) for s,v in features.shapes(m.astype('uint8'),mask=m,transform=T)]
g=shapely.union_all(P).simplify(4).buffer(4).buffer(-4).intersection(hull).difference(cut); g=g.buffer(-5).buffer(5).simplify(2)
out=[q for q in getattr(g,'geoms',[g]) if q.area>=MINA]; out=[shapely.Polygon(q.exterior,[r for r in q.interiors if shapely.Polygon(r).area>900]) for q in out]
# owner request: the field inside the Crew stadium is the open middle of its county footprint
CREW=tf(shapely.Point(-83.01711,39.96847),t); crew=[shapely.Polygon(r) for f in load('data/buildings.geojson') for q in getattr(ft(f),'geoms',[ft(f)]) for r in q.interiors if shapely.Polygon(r).area>40000 and shapely.Polygon(r).distance(CREW)<150]
print('Crew field',[round(q.area) for q in crew]); out=[q for q in out if not any(q.intersects(c) for c in crew)]+crew
# the ballpark is drawn as one field, infield dirt included
PARK=tf(shapely.Point(-83.01065,39.96845),t); i=max((i for i,q in enumerate(out) if q.distance(PARK)<250),key=lambda i:out[i].area); f=shapely.Polygon(out[i].buffer(50).buffer(-50).exterior).difference(cut); out[i]=max(getattr(f,'geoms',[f]),key=lambda q:q.area); print('ballpark',round(out[i].area))
for q in out: L['features'].append({'type':'Feature','properties':{'k':'park','b':2},'geometry':mapping(shapely.set_precision(tf(q,b),1e-6))})
json.dump(L,open('data/land.geojson','w'),separators=(',',':')); print('patches',len(out),'acres',round(sum(q.area for q in out)/43560,1))
