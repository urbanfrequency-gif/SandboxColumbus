"""Owner request: fills in the I-70 / I-71 split at the southeast corner, which was thin separate lines with blank space between.
Adds one solid roadway with its ramps (k=hf) to data/streets.geojson and the grass between the roads (k=park, b=3) to data/land.geojson.
Run after build_streets.py and build_ground.py; safe to run again. Usage: python3 scripts/fill_highway.py [folder of LiDAR grids, to check the grass]"""
import json,sys,glob,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p)); parts=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon']
BOX=shapely.union_all([shapely.box(1831000,711000,1835600,714700),shapely.box(1835500,709000,1842300,713600)])   # the corner in state plane feet, then I-70 east until it leaves the view
R=load('raw/osm_streets_2026-12-25.geojson')['features']; H=[];city=[]
W={'primary':26,'secondary':24,'tertiary':20,'unclassified':14,'residential':13,'living_street':12}
for f in R:
    p=f['properties']; h=p['highway']; g=tf(shape(f['geometry']),t).intersection(BOX.buffer(300))
    if g.is_empty: continue
    n=int(p.get('lanes') or 2)
    if h=='motorway': H.append(g.buffer(n*6+10,cap_style=2))
    elif h=='motorway_link': H.append(g.buffer(n*6+5,cap_style=2))
    elif h in W and p.get('name'): city.append(g.buffer(W[h]))
u=shapely.union_all(H).buffer(2); road=u.buffer(28).buffer(-28).intersection(BOX); road=shapely.union_all([q for q in parts(road) if q.area>8000]).simplify(2)
L=load('data/land.geojson'); L['features']=[f for f in L['features'] if f['properties'].get('b')!=3]; S=load('data/streets.geojson'); S['features']=[f for f in S['features'] if f['properties']['k']!='hf']
other=shapely.union_all([tf(shape(f['geometry']).buffer(0),t) for d in (L['features'],load('data/lots.geojson')['features'],load('data/flat.geojson')['features']) for f in d]+city)
gr=u.buffer(190).buffer(-190).intersection(BOX).difference(road).difference(other).buffer(-6).buffer(6); gr=[q.simplify(2) for q in parts(gr) if q.area>1500]
out=lambda p,g:{'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g,b),1e-6))}
S['features']+=[out({'k':'hf'},q) for q in parts(road)]; L['features']+=[out({'k':'park','b':3},q) for q in gr]
json.dump(S,open('data/streets.geojson','w'),separators=(',',':')); json.dump(L,open('data/land.geojson','w'),separators=(',',':'))
print('roadway acres',round(road.area/43560,1),'grass acres',round(sum(q.area for q in gr)/43560,1),'pieces',len(gr))
if len(sys.argv)>1:
    G=shapely.union_all(gr); shapely.prepare(G); shapely.prepare(road); a=[];r=[]
    for f in glob.glob(sys.argv[1]+'/BS*.npz'):
        d=np.load(f); x0,y0=float(d['x0']),float(d['y0'])
        if not BOX.intersects(shapely.box(x0,y0,x0+1250,y0+1250)): continue
        X,Y=np.meshgrid(x0+np.arange(500)*2.5+1.25,y0+np.arange(500)*2.5+1.25); k=d['cnt']>0
        a.append(d['I'][k&shapely.contains_xy(G,X,Y)]); r.append(d['I'][k&shapely.contains_xy(road,X,Y)])
    a,r=np.concatenate(a),np.concatenate(r); print('LiDAR covers',round(len(a)*6.25/G.area,2),'of the grass; median brightness grass',round(np.median(a)),'road',round(np.median(r)))
