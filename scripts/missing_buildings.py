"""Finds buildings the county footprint file lacks: tall, solid shapes in the USGS LiDAR (flown March 4, 2022) that no footprint covers.
Usage: python3 scripts/missing_buildings.py <folder of .npz grids>   -> prints and writes /tmp/missing.geojson for a person to check"""
import sys,json,glob,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape,mapping
from scipy import ndimage as nd
from rasterio import features,transform as rt
C=2.5; t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p))['features']; ft=lambda f:tf(shape(f['geometry']).buffer(0),t)
hull=shapely.union_all([ft(f) for f in load('data/lots.geojson')]).convex_hull.buffer(200)
bld=shapely.union_all([ft(f) for f in load('data/buildings.geojson') if 'lidar' not in f['properties']]); hw=shapely.union_all([tf(shape(f['geometry']),t).buffer(40) for f in load('raw/osm_streets_2026-12-25.geojson') if f['properties']['highway'].startswith('motorway') or f['properties'].get('bridge')])
B=[np.floor(v/1250)*1250 for v in hull.bounds[:2]]+[np.ceil(v/1250)*1250 for v in hull.bounds[2:]]
W0=W=int((B[2]-B[0])/C); W,H=int((B[2]-B[0])/C),int((B[3]-B[1])/C); A={k:np.zeros((H,W),'f4') for k in('z','top','cnt','ck','m')}
for f in glob.glob(sys.argv[1]+'/BS*.npz'):
    d=np.load(f); i,j=int((float(d['x0'])-B[0])/C),int((float(d['y0'])-B[1])/C)
    if 0<=i<W and 0<=j<H:
        for k in A: A[k][j:j+500,i:i+500]=d[k]
has=A['cnt']>0; near=nd.distance_transform_edt(~has,return_distances=False,return_indices=True); gz=nd.median_filter(A['z'][tuple(near)],5)
top=np.where(A['ck']>0,A['top'],gz); hgt=top-gz; tree=A['m']/np.maximum(A['ck'],1)
solid=(hgt>9)&(tree<.35)&~has; solid=nd.binary_opening(nd.binary_closing(solid,iterations=1),np.ones((9,9)))
T=rt.Affine(C,0,B[0],0,C,B[1]); out=[]
have=features.rasterize([bld.buffer(6)],(H,W),transform=T)>0; solid=nd.binary_opening(solid&~have,np.ones((7,7)))
for s,v in features.shapes(solid.astype('uint8'),mask=solid,transform=T):
    f=shape(s)
    for e in getattr(f,'geoms',[f]):
        if e.area<1500 or not hull.contains(e.centroid) or e.intersection(hw).area>.3*e.area: continue
        x0,y0,x1,y1=[int(v) for v in ((e.bounds[0]-B[0])/C,(e.bounds[1]-B[1])/C,(e.bounds[2]-B[0])/C,(e.bounds[3]-B[1])/C)]; z=hgt[y0:y1,x0:x1]; z=z[solid[y0:y1,x0:x1]]; h=float(np.median(z)); r=float(np.percentile(z,90)-np.percentile(z,10))
        out.append((e.area,h,r,e))
fs=[]
for a,h,r,e in sorted(out,key=lambda x:-x[0]): c=tf(e.centroid,b).coords[0]; print(len(fs),round(a),'sf',round(h),'ft spread',round(r),[round(v) for v in e.centroid.coords[0]],round(c[1],5),round(c[0],5)); fs.append({'type':'Feature','properties':{'h':round(h*.3048,1)},'geometry':mapping(e)})

json.dump(fs,open('/tmp/missing.json','w'))
# Checked by eye and really missing. Others found were courtyards, roof gardens, or buildings on lots the county now lists as open (likely torn down since March 2022).
ADD={'National Veterans Memorial and Museum':(-83.00817,39.96195),'Abbott warehouse, N Fifth St':(-82.99649,39.97142)}
if '--add' in sys.argv:
    BF="data/buildings.geojson"; D=json.load(open(BF)); all_=shapely.union_all([ft(f) for f in D['features']])
    for n,c in ADD.items():
        p=tf(shapely.Point(c),t)
        if all_.buffer(1).contains(p): print('already there:',n); continue
        e=next(x[3] for x in out if x[3].distance(p)<20); x0,y0,x1,y1=[int(v) for v in ((e.bounds[0]-B[0])/C,(e.bounds[1]-B[1])/C,(e.bounds[2]-B[0])/C+1,(e.bounds[3]-B[1])/C+1)]
        ins=features.rasterize([e],(H,W0),transform=T)>0; z=nd.median_filter(np.where(ins,hgt,0)[y0:y1,x0:x1],7); inn=ins[y0:y1,x0:x1]; mid=float(np.median(z[inn])); T2=rt.Affine(C,0,B[0]+x0*C,0,C,B[1]+y0*C)
        base=e.simplify(6) if e.minimum_rotated_rectangle.area*.93>e.area else e.minimum_rotated_rectangle; parts=[]
        hi=nd.binary_opening(inn&(z>float(np.percentile(z[inn],25))+15),np.ones((9,9)))   # a clearly taller part becomes its own block
        for s,v in features.shapes(hi.astype('uint8'),mask=hi,transform=T2):
            q=shape(s)
            if q.area>5000: r=q.minimum_rotated_rectangle; q=(r if q.area>.9*r.area else q.simplify(6)).intersection(base); parts.append((q,float(np.median(z[hi]))))
        low=base.difference(shapely.union_all([q for q,_ in parts])) if parts else base; lz=z[inn&~hi]
        for q,h in parts+[(low,float(np.median(lz)))]:
            D['features'].append({'type':'Feature','properties':{'h':round(h*.3048,1)},'geometry':mapping(shapely.set_precision(tf(q,b),1e-6))}); print('added',n,round(q.area),'sf',round(h),'ft')
    json.dump(D,open(BF,"w"),separators=(',',':'))
